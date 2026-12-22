package config

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
	"strings"
)

const minJWTSecretLen = 32

// Claves que estuvieron publicadas en este repositorio: cualquiera puede firmar sesiones con ellas.
var publicJWTSecrets = map[string]bool{
	"compostiot-local-dev-secret-change-in-prod":                 true,
	"cambia-esta-clave-en-produccion":                            true,
	"reemplaza-por-una-clave-larga-y-aleatoria-de-32-caracteres": true,
}

// resolveJWTSecret usa la clave configurada o, si no hay, una aleatoria guardada junto a la BD
// (archivo <bd>.jwt-key, solo legible por el usuario) para que las sesiones sobrevivan a un reinicio.
func resolveJWTSecret(configured, dbPath string) (string, error) {
	configured = strings.TrimSpace(configured)
	if configured != "" {
		if publicJWTSecrets[configured] {
			return "", errors.New("COMPOST_JWT_SECRET es un valor de ejemplo publicado en el repositorio: usa uno propio (openssl rand -hex 32) o déjalo vacío para generarlo automáticamente")
		}
		if len(configured) < minJWTSecretLen {
			return "", fmt.Errorf("COMPOST_JWT_SECRET debe tener al menos %d caracteres (openssl rand -hex 32) o quedar vacío para generarlo automáticamente", minJWTSecretLen)
		}
		return configured, nil
	}
	if dbPath == ":memory:" {
		return randomSecret()
	}

	path := dbPath + ".jwt-key"
	raw, err := os.ReadFile(path)
	if err == nil {
		secret := strings.TrimSpace(string(raw))
		if len(secret) < minJWTSecretLen {
			return "", fmt.Errorf("el archivo de clave %s está dañado: bórralo para generar otro (habrá que iniciar sesión de nuevo)", path)
		}
		return secret, nil
	}
	if !errors.Is(err, fs.ErrNotExist) {
		return "", fmt.Errorf("no se pudo leer la clave de sesiones: %w", err)
	}
	secret, err := randomSecret()
	if err != nil {
		return "", err
	}
	if err := os.WriteFile(path, []byte(secret+"\n"), 0o600); err != nil {
		return "", fmt.Errorf("no se pudo guardar la clave de sesiones: %w", err)
	}
	return secret, nil
}
