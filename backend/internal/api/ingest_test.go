package api_test

import (
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"sync"
	"testing"
	"time"

	"github.com/compostiot/backend/internal/api"
)

func setupPileAndGateway(t *testing.T, ts *httptest.Server) (token, key string, pileID int64) {
	t.Helper()
	token = login(t, ts.URL, "instructor", testAdminPassword)
	resp := doJSON(t, http.MethodPost, ts.URL+"/api/v1/piles", token, "", map[string]any{"name": "Pila", "node_id": "NODO-01"})
	var pile api.PileDTO
	_ = json.NewDecoder(resp.Body).Decode(&pile)
	resp.Body.Close()
	resp = doJSON(t, http.MethodPost, ts.URL+"/api/v1/devices", token, "", map[string]string{"name": "GW"})
	var dev struct {
		APIKey string `json:"api_key"`
	}
	_ = json.NewDecoder(resp.Body).Decode(&dev)
	resp.Body.Close()
	if pile.ID == 0 || dev.APIKey == "" {
		t.Fatal("no se pudo preparar la pila o el gateway")
	}
	return token, dev.APIKey, pile.ID
}

func reading(seq any, temp float64, extra map[string]any) map[string]any {
	m := map[string]any{"node_id": "NODO-01", "temperature_c": temp, "humidity_pct": 54.0, "ph": nil, "seq": seq}
	for k, v := range extra {
		m[k] = v
	}
	return m
}

func ingest(t *testing.T, ts *httptest.Server, key string, body map[string]any) (int, api.ReadingDTO) {
	t.Helper()
	resp := doJSON(t, http.MethodPost, ts.URL+"/api/v1/ingest/readings", "", key, body)
	defer resp.Body.Close()
	var out struct {
		Reading api.ReadingDTO `json:"reading"`
	}
	_ = json.NewDecoder(resp.Body).Decode(&out)
	return resp.StatusCode, out.Reading
}

func getReadings(t *testing.T, url, token string) []api.ReadingDTO {
	t.Helper()
	resp := doJSON(t, http.MethodGet, url, token, "", nil)
	defer resp.Body.Close()
	var out []api.ReadingDTO
	if err := json.NewDecoder(resp.Body).Decode(&out); err != nil {
		t.Fatalf("lecturas: %v", err)
	}
	return out
}

func TestRetryIsNotStoredTwice(t *testing.T) {
	ts := setupTestServer(t)
	token, key, pileID := setupPileAndGateway(t, ts)

	status, first := ingest(t, ts, key, reading(7, 50, map[string]any{"ph": 7.1, "age_s": 0}))
	if status != http.StatusCreated {
		t.Fatalf("primera lectura: %d", status)
	}
	status, again := ingest(t, ts, key, reading(7, 50, map[string]any{"ph": 7.1, "age_s": 9}))
	if status != http.StatusOK || again.ID != first.ID {
		t.Fatalf("reintento: status=%d id=%d (esperaba 200 y id %d)", status, again.ID, first.ID)
	}

	// Reintentos simultáneos: solo uno crea la lectura
	var wg sync.WaitGroup
	codes := make([]int, 8)
	for i := range codes {
		wg.Add(1)
		go func() {
			defer wg.Done()
			codes[i], _ = ingest(t, ts, key, reading(8, 51, nil))
		}()
	}
	wg.Wait()
	created := 0
	for _, c := range codes {
		if c == http.StatusCreated {
			created++
		}
	}
	if created != 1 {
		t.Fatalf("se crearon %d lecturas con reintentos simultáneos: %v", created, codes)
	}

	// Lecturas distintas que no deben confundirse con un reintento
	for name, body := range map[string]map[string]any{
		"mismo seq, otro valor (nodo reiniciado)": reading(7, 50.1, map[string]any{"ph": 7.1}),
		"mismo seq, pH ausente":                   reading(7, 50, nil),
		"mismo seq y valores una hora antes":      reading(7, 50, map[string]any{"ph": 7.1, "age_s": 3600}),
		"otro seq, mismos valores":                reading(9, 50, map[string]any{"ph": 7.1}),
		"sin seq":                                 reading(nil, 50, map[string]any{"ph": 7.1}),
		"sin seq otra vez":                        reading(nil, 50, map[string]any{"ph": 7.1}),
	} {
		if status, _ := ingest(t, ts, key, body); status != http.StatusCreated {
			t.Errorf("%s: status=%d, esperaba 201", name, status)
		}
	}
	if got := getReadings(t, fmt.Sprintf("%s/api/v1/piles/%d/readings", ts.URL, pileID), token); len(got) != 8 {
		t.Fatalf("hay %d lecturas, esperaba 8", len(got))
	}
}

func TestDelayedReadingsKeepMeasurementTime(t *testing.T) {
	ts := setupTestServer(t)
	token, key, pileID := setupPileAndGateway(t, ts)
	start := time.Now().UTC().Truncate(time.Second)

	// La lectura en vivo llega antes que las atrasadas de un corte de WiFi
	ingest(t, ts, key, reading(20, 60, map[string]any{"age_s": 0}))
	for i, age := range []int{3000, 2700, 2400} {
		if status, _ := ingest(t, ts, key, reading(10+i, 20+float64(i), map[string]any{"age_s": age})); status != http.StatusCreated {
			t.Fatalf("lectura atrasada: %d", status)
		}
	}

	got := getReadings(t, fmt.Sprintf("%s/api/v1/piles/%d/readings", ts.URL, pileID), token)
	if len(got) != 4 || got[3].TemperatureC != 60 {
		t.Fatalf("orden inesperado: %+v", got)
	}
	for i, age := range []time.Duration{3000, 2700, 2400} {
		at, _ := time.Parse(time.RFC3339, got[i].RecordedAt)
		if diff := at.Sub(start.Add(-age * time.Second)); diff < -time.Second || diff > 5*time.Second {
			t.Errorf("lectura %d quedó con hora %s (desvío %s)", i, got[i].RecordedAt, diff)
		}
		// Su fase es la de ese momento: aún no existía la lectura de 60 °C
		if got[i].Phase != "mesofila_inicial" {
			t.Errorf("lectura %d: fase %s", i, got[i].Phase)
		}
	}

	// La sincronización por fecha de llegada incluye las atrasadas
	resp := doJSON(t, http.MethodGet, ts.URL+"/api/v1/sync/snapshot?since="+start.Format(time.RFC3339), token, "", nil)
	var snap struct {
		Readings []api.ReadingDTO `json:"readings"`
	}
	_ = json.NewDecoder(resp.Body).Decode(&snap)
	resp.Body.Close()
	if len(snap.Readings) != 4 {
		t.Fatalf("la sincronización devolvió %d lecturas, esperaba 4", len(snap.Readings))
	}

	for _, bad := range []int{-1, 31 * 24 * 3600} {
		if status, _ := ingest(t, ts, key, reading(30, 40, map[string]any{"age_s": bad})); status != http.StatusBadRequest {
			t.Errorf("age_s=%d: status=%d", bad, status)
		}
	}
}

func TestLoginIsRateLimited(t *testing.T) {
	ts := setupTestServer(t)
	try := func(user, password string) *http.Response {
		resp := doJSON(t, http.MethodPost, ts.URL+"/api/v1/auth/login", "", "", map[string]string{"username": user, "password": password})
		resp.Body.Close()
		return resp
	}
	for i := range 10 {
		if resp := try("instructor", "mala"); resp.StatusCode != http.StatusUnauthorized {
			t.Fatalf("intento %d: %d", i, resp.StatusCode)
		}
	}
	resp := try("instructor", testAdminPassword)
	if resp.StatusCode != http.StatusTooManyRequests || resp.Header.Get("Retry-After") == "" {
		t.Fatalf("tras 10 fallos: status=%d", resp.StatusCode)
	}
	if resp := try("otro", "mala"); resp.StatusCode != http.StatusUnauthorized {
		t.Fatalf("el bloqueo afectó a otro usuario: %d", resp.StatusCode)
	}
}
