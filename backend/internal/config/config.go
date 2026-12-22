package config

import (
	"crypto/rand"
	"encoding/hex"
	"flag"
	"os"
	"strconv"
	"time"
)

type Config struct {
	Port       string
	DBPath     string
	JWTSecret  string
	ServerName string
	WebDir     string
	TokenTTL   time.Duration
	SeedDemo   bool
	// Contraseña del primer administrador (vacía: se genera una y se muestra en el registro)
	AdminPassword string
}

func Load() (Config, error) {
	cfg := Config{
		Port:       envOrDefault("COMPOST_PORT", "8080"),
		DBPath:     envOrDefault("COMPOST_DB_PATH", "./compostiot.db"),
		JWTSecret:  os.Getenv("COMPOST_JWT_SECRET"),
		ServerName: envOrDefault("COMPOST_SERVER_NAME", "CompostIOT Localhost"),
		WebDir:     envOrDefault("COMPOST_WEB_DIR", autoDetectWebDir()),
		TokenTTL:   24 * time.Hour,
		SeedDemo:   envBool("COMPOST_SEED_DEMO", false),

		AdminPassword: os.Getenv("COMPOST_ADMIN_PASSWORD"),
	}

	if ttlHours := os.Getenv("COMPOST_TOKEN_TTL_HOURS"); ttlHours != "" {
		if h, err := strconv.Atoi(ttlHours); err == nil && h > 0 {
			cfg.TokenTTL = time.Duration(h) * time.Hour
		}
	}

	flag.StringVar(&cfg.Port, "port", cfg.Port, "Puerto HTTP del servidor")
	flag.StringVar(&cfg.DBPath, "db", cfg.DBPath, "Ruta del archivo SQLite")
	flag.StringVar(&cfg.ServerName, "server-name", cfg.ServerName, "Nombre visible del servidor")
	flag.StringVar(&cfg.WebDir, "web-dir", cfg.WebDir, "Carpeta estática del frontend web (web/dist) para servir todo en un solo puerto")
	flag.BoolVar(&cfg.SeedDemo, "seed-demo", cfg.SeedDemo, "Cargar pilas y lecturas de demostración si la BD está vacía")
	flag.Parse()

	secret, err := resolveJWTSecret(cfg.JWTSecret, cfg.DBPath)
	if err != nil {
		return Config{}, err
	}
	cfg.JWTSecret = secret
	return cfg, nil
}

func randomSecret() (string, error) {
	b := make([]byte, 32)
	if _, err := rand.Read(b); err != nil {
		return "", err
	}
	return hex.EncodeToString(b), nil
}

func envOrDefault(key, fallback string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return fallback
}

func envBool(key string, fallback bool) bool {
	v := os.Getenv(key)
	if v == "" {
		return fallback
	}
	b, err := strconv.ParseBool(v)
	if err != nil {
		return fallback
	}
	return b
}

func autoDetectWebDir() string {
	for _, candidate := range []string{"./web-dist", "../web/dist"} {
		if info, err := os.Stat(candidate + "/index.html"); err == nil && !info.IsDir() {
			return candidate
		}
	}
	return ""
}
