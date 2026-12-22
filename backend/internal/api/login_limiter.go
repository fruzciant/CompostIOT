package api

import (
	"net"
	"net/http"
	"strings"
	"sync"
	"time"
)

// Límite de intentos fallidos de login. El límite por usuario es más alto que el de
// origen+usuario: frena ataques repartidos entre muchas IP sin que un solo equipo
// bloquee fácilmente la cuenta de otro.
const (
	loginWindow          = 15 * time.Minute
	loginMaxPerOrigin    = 10
	loginMaxPerUser      = 100
	loginMaxTrackedItems = 10000
)

type loginCounter struct {
	count   int
	resetAt time.Time
}

type loginLimiter struct {
	mu       sync.Mutex
	counters map[string]*loginCounter
	now      func() time.Time
}

func newLoginLimiter() *loginLimiter {
	return &loginLimiter{counters: make(map[string]*loginCounter), now: time.Now}
}

func loginKeys(origin, username string) (byOrigin, byUser string) {
	user := strings.ToLower(username)
	return "o|" + origin + "|" + user, "u|" + user
}

// begin reserva un intento antes de verificar la contraseña (así tampoco se evade con
// peticiones simultáneas). Devuelve cuánto hay que esperar, o 0 si el intento se permite.
func (l *loginLimiter) begin(origin, username string) time.Duration {
	l.mu.Lock()
	defer l.mu.Unlock()
	now := l.now()
	if len(l.counters) >= loginMaxTrackedItems {
		for k, c := range l.counters {
			if !now.Before(c.resetAt) {
				delete(l.counters, k)
			}
		}
		if len(l.counters) >= loginMaxTrackedItems {
			return time.Minute
		}
	}
	byOrigin, byUser := loginKeys(origin, username)
	a, b := l.counter(byOrigin, now), l.counter(byUser, now)
	if a.count >= loginMaxPerOrigin {
		return a.resetAt.Sub(now)
	}
	if b.count >= loginMaxPerUser {
		return b.resetAt.Sub(now)
	}
	a.count++
	b.count++
	return 0
}

func (l *loginLimiter) counter(key string, now time.Time) *loginCounter {
	c, ok := l.counters[key]
	if !ok || !now.Before(c.resetAt) {
		c = &loginCounter{resetAt: now.Add(loginWindow)}
		l.counters[key] = c
	}
	return c
}

// success borra los fallos de este origen y devuelve el intento reservado del usuario.
func (l *loginLimiter) success(origin, username string) {
	l.mu.Lock()
	defer l.mu.Unlock()
	byOrigin, byUser := loginKeys(origin, username)
	delete(l.counters, byOrigin)
	if c, ok := l.counters[byUser]; ok && c.count > 0 {
		c.count--
	}
}

// clientOrigin devuelve la IP del cliente. X-Forwarded-For solo se tiene en cuenta si la
// conexión viene de una red privada (Caddy en el mismo equipo), y solo su último valor.
func clientOrigin(r *http.Request) string {
	host, _, err := net.SplitHostPort(r.RemoteAddr)
	if err != nil {
		host = r.RemoteAddr
	}
	ip := net.ParseIP(host)
	if ip != nil && (ip.IsLoopback() || ip.IsPrivate()) {
		parts := strings.Split(r.Header.Get("X-Forwarded-For"), ",")
		if fwd := net.ParseIP(strings.TrimSpace(parts[len(parts)-1])); fwd != nil {
			return fwd.String()
		}
	}
	return host
}
