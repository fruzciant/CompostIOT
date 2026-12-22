package config

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestResolveJWTSecretRejectsPublicAndShort(t *testing.T) {
	dbPath := filepath.Join(t.TempDir(), "c.db")
	for secret := range publicJWTSecrets {
		if _, err := resolveJWTSecret(secret, dbPath); err == nil {
			t.Errorf("se aceptó la clave pública %q", secret)
		}
	}
	if _, err := resolveJWTSecret("corta", dbPath); err == nil {
		t.Error("se aceptó una clave corta")
	}
	own := strings.Repeat("x", minJWTSecretLen)
	if got, err := resolveJWTSecret(own, dbPath); err != nil || got != own {
		t.Errorf("clave propia rechazada: %q %v", got, err)
	}
}

func TestResolveJWTSecretGeneratesAndPersists(t *testing.T) {
	dbPath := filepath.Join(t.TempDir(), "c.db")
	first, err := resolveJWTSecret("", dbPath)
	if err != nil || len(first) < minJWTSecretLen {
		t.Fatalf("clave generada inválida: %q %v", first, err)
	}
	if again, err := resolveJWTSecret("", dbPath); err != nil || again != first {
		t.Fatalf("la clave cambió tras reiniciar: %v", err)
	}
	info, err := os.Stat(dbPath + ".jwt-key")
	if err != nil || info.Mode().Perm() != 0o600 {
		t.Fatalf("permisos inesperados: %v %v", info, err)
	}
	if other, _ := resolveJWTSecret("", filepath.Join(t.TempDir(), "c.db")); other == first {
		t.Fatal("dos instalaciones comparten la misma clave")
	}
}
