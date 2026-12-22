package db

import (
	"database/sql"
	"path/filepath"
	"testing"

	"github.com/compostiot/backend/internal/auth"
)

func passwordWorks(t *testing.T, s *Store, user, password string) bool {
	t.Helper()
	var hash string
	if err := s.DB.QueryRow(`SELECT password_hash FROM users WHERE username = ?`, user).Scan(&hash); err != nil {
		t.Fatalf("usuario %s: %v", user, err)
	}
	return auth.CheckPassword(hash, password)
}

func TestSeedWithoutDemoHasNoPublishedCredentials(t *testing.T) {
	s, err := Open(":memory:")
	if err != nil {
		t.Fatal(err)
	}
	defer s.Close()
	for _, weak := range []string{"corta", demoAdminPassword} {
		if err := s.SeedDefaults(false, weak); err == nil {
			t.Errorf("se aceptó la contraseña %q", weak)
		}
	}
	if err := s.SeedDefaults(false, ""); err != nil {
		t.Fatal(err)
	}
	var users int
	_ = s.DB.QueryRow(`SELECT COUNT(*) FROM users`).Scan(&users)
	if users != 1 || passwordWorks(t, s, demoAdminUser, demoAdminPassword) {
		t.Fatalf("usuarios=%d o la contraseña publicada sigue valiendo", users)
	}
}

func TestLeavingDemoModeRetiresOnlyPublishedPasswords(t *testing.T) {
	s, err := Open(":memory:")
	if err != nil {
		t.Fatal(err)
	}
	defer s.Close()
	if err := s.SeedDefaults(true, ""); err != nil {
		t.Fatal(err)
	}
	if !passwordWorks(t, s, demoAdminUser, demoAdminPassword) {
		t.Fatal("el modo demostración debe conservar sus credenciales")
	}
	own, _ := auth.HashPassword("propia-del-aprendiz")
	_, _ = s.DB.Exec(`UPDATE users SET password_hash = ? WHERE username = ?`, own, demoAprendizUser)

	if err := s.SeedDefaults(false, "nueva-clave-admin"); err != nil {
		t.Fatal(err)
	}
	if !passwordWorks(t, s, demoAdminUser, "nueva-clave-admin") {
		t.Error("no se aplicó COMPOST_ADMIN_PASSWORD")
	}
	if !passwordWorks(t, s, demoAprendizUser, "propia-del-aprendiz") {
		t.Error("se cambió una contraseña que no era la publicada")
	}
	// Un reinicio no pisa la contraseña vigente
	if err := s.SeedDefaults(false, "otra-clave-distinta"); err != nil {
		t.Fatal(err)
	}
	if !passwordWorks(t, s, demoAdminUser, "nueva-clave-admin") {
		t.Error("el reinicio cambió una contraseña propia")
	}
}

func TestMigratesDatabaseWithoutReceivedAt(t *testing.T) {
	path := filepath.Join(t.TempDir(), "vieja.db")
	raw, err := sql.Open("sqlite", path)
	if err != nil {
		t.Fatal(err)
	}
	_, err = raw.Exec(`CREATE TABLE readings (id INTEGER PRIMARY KEY AUTOINCREMENT, pile_id INTEGER NOT NULL, temperature_c REAL NOT NULL,
		humidity_pct REAL NOT NULL, ph REAL, phase TEXT NOT NULL, power_source TEXT NOT NULL DEFAULT 'mains', battery_v REAL, rssi INTEGER,
		seq INTEGER, recorded_at TEXT NOT NULL);
		INSERT INTO readings (pile_id, temperature_c, humidity_pct, phase, recorded_at) VALUES (1, 50, 50, 'termofila', '2026-12-01T10:00:00Z');`)
	if err != nil {
		t.Fatal(err)
	}
	raw.Close()

	for range 2 { // la segunda apertura comprueba que repetir la migración no hace daño
		s, err := Open(path)
		if err != nil {
			t.Fatal(err)
		}
		var received string
		if err := s.DB.QueryRow(`SELECT received_at FROM readings`).Scan(&received); err != nil || received != "2026-12-01T10:00:00Z" {
			t.Fatalf("received_at=%q err=%v", received, err)
		}
		s.Close()
	}
}
