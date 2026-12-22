package api

import (
	"fmt"
	"net/http"
	"testing"
	"time"
)

func TestLoginLimiterWindows(t *testing.T) {
	now := time.Unix(0, 0)
	l := newLoginLimiter()
	l.now = func() time.Time { return now }

	// Entrar bien borra los fallos previos
	for range loginMaxPerOrigin - 1 {
		l.begin("a", "ana")
	}
	l.begin("a", "ana")
	l.success("a", "ana")
	if l.begin("a", "ana") != 0 {
		t.Fatal("bloqueado después de un login correcto")
	}

	// Un ataque desde muchas IP choca con el límite por usuario, y caduca
	blocked := false
	for i := range loginMaxPerUser + 1 {
		blocked = l.begin(fmt.Sprint(i), "Luis") > 0
	}
	if !blocked {
		t.Fatal("el ataque repartido no se bloqueó")
	}
	now = now.Add(loginWindow)
	if l.begin("x", "luis") != 0 {
		t.Fatal("el bloqueo no caducó")
	}
}

func TestClientOrigin(t *testing.T) {
	for _, c := range []struct{ remote, fwd, want string }{
		{"203.0.113.5:1234", "198.51.100.1", "203.0.113.5"}, // directo: la cabecera no se cree
		{"172.18.0.3:1234", "10.0.0.1, 198.51.100.7", "198.51.100.7"},
		{"192.168.1.20:1234", "", "192.168.1.20"},
	} {
		r := &http.Request{RemoteAddr: c.remote, Header: http.Header{}}
		r.Header.Set("X-Forwarded-For", c.fwd)
		if got := clientOrigin(r); got != c.want {
			t.Errorf("%+v: %s", c, got)
		}
	}
}
