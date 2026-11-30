// Server host handling for the scale firmware.
//
// The host is chosen during setup (captive portal field or the `api_host`
// serial command) and stored in EEPROM. This header has no Arduino
// dependencies so hardware/tests/server_host_host_driver.cpp can compile it
// on a desktop.
#ifndef SPOOLIO_SERVER_HOST_H
#define SPOOLIO_SERVER_HOST_H

#include <stddef.h>
#include <string.h>

// Host used by a device that has never been set up.
#define DEFAULT_SERVER_HOST "filamentarium.app"
// Host that firmware released before the host became configurable always
// called. A device that already holds an API key but no stored host was
// provisioned against it, so it keeps calling it after an upgrade.
#define LEGACY_SERVER_HOST "www.spoolio.co.uk"

// Storage size in bytes, including the terminating NUL.
#define SERVER_HOST_LEN 64

enum ServerHostSource {
  SERVER_HOST_STORED = 0,
  SERVER_HOST_LEGACY = 1,
  SERVER_HOST_DEFAULT = 2
};

static inline bool serverHostIsSpace(char c) {
  return c == ' ' || c == '\t' || c == '\r' || c == '\n';
}

static inline char serverHostLower(char c) {
  return (c >= 'A' && c <= 'Z') ? (char)(c - 'A' + 'a') : c;
}

// Turns what a person typed into the canonical stored form: a lower-case
// `host` or `host:port`. Accepts surrounding spaces, an `https://` prefix and
// trailing slashes. Rejects other schemes (the firmware only speaks HTTPS),
// paths, and anything that is not a plain DNS name or IPv4 address.
// `out` must hold at least SERVER_HOST_LEN bytes. Returns false and leaves
// `out` untouched when the input is not acceptable.
static inline bool normalizeServerHost(const char* input, char* out) {
  if (!input || !out) return false;

  const char* start = input;
  while (*start && serverHostIsSpace(*start)) start++;
  size_t len = strlen(start);
  while (len > 0 && serverHostIsSpace(start[len - 1])) len--;

  static const char scheme[] = "https://";
  const size_t schemeLen = sizeof(scheme) - 1;
  if (len >= schemeLen) {
    bool hasScheme = true;
    for (size_t i = 0; i < schemeLen; i++) {
      if (serverHostLower(start[i]) != scheme[i]) { hasScheme = false; break; }
    }
    if (hasScheme) { start += schemeLen; len -= schemeLen; }
  }
  while (len > 0 && start[len - 1] == '/') len--;

  if (len == 0 || len >= SERVER_HOST_LEN) return false;

  char buf[SERVER_HOST_LEN];
  size_t colon = len;  // index of the port separator, or len when absent
  for (size_t i = 0; i < len; i++) {
    char c = serverHostLower(start[i]);
    if (c == ':') {
      if (colon != len) return false;  // only one port separator
      colon = i;
    } else if (colon != len) {
      if (c < '0' || c > '9') return false;  // port is digits only
    } else if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '.' || c == '-')) {
      return false;
    }
    buf[i] = c;
  }
  buf[len] = '\0';

  // Host part: non-empty, and no label starts or ends with '.' or '-'.
  if (colon == 0) return false;
  if (buf[0] == '.' || buf[0] == '-') return false;
  if (buf[colon - 1] == '.' || buf[colon - 1] == '-') return false;
  for (size_t i = 1; i < colon; i++) {
    if (buf[i] == '.' && buf[i - 1] == '.') return false;
  }

  if (colon != len) {
    size_t digits = len - colon - 1;
    if (digits == 0 || digits > 5) return false;
    unsigned long port = 0;
    for (size_t i = colon + 1; i < len; i++) port = port * 10 + (unsigned long)(buf[i] - '0');
    if (port == 0 || port > 65535) return false;
  }

  memcpy(out, buf, len + 1);
  return true;
}

// Picks the host to use at boot. `stored` is the raw SERVER_HOST_LEN bytes
// read from EEPROM, which are 0xFF on a device that has never stored a host.
// `out` must hold at least SERVER_HOST_LEN bytes.
static inline ServerHostSource resolveServerHost(const char* stored, bool hasApiKey, char* out) {
  if (stored && memchr(stored, '\0', SERVER_HOST_LEN) != NULL) {
    char canonical[SERVER_HOST_LEN];
    // Only trust bytes that are already in canonical form; anything else is
    // unwritten or foreign EEPROM content.
    if (normalizeServerHost(stored, canonical) && strcmp(stored, canonical) == 0) {
      strcpy(out, canonical);
      return SERVER_HOST_STORED;
    }
  }
  if (hasApiKey) {
    strcpy(out, LEGACY_SERVER_HOST);
    return SERVER_HOST_LEGACY;
  }
  strcpy(out, DEFAULT_SERVER_HOST);
  return SERVER_HOST_DEFAULT;
}

#endif  // SPOOLIO_SERVER_HOST_H
