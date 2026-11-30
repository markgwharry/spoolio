// Desktop driver for hardware/SpoolioESP8266/ServerHost.h, used by
// tests/test_server_host_firmware.py.
//
//   driver normalize <input>
//       prints ok=1 and host=<canonical>, or ok=0
//   driver resolve <stored-bytes-as-hex> <has-api-key: 0|1>
//       prints source=<stored|legacy|default> and host=<host>
//       The hex string is padded to SERVER_HOST_LEN bytes with 0xFF, which is
//       what unwritten EEPROM reads as.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

#include "../SpoolioESP8266/ServerHost.h"

int main(int argc, char** argv) {
  if (argc == 3 && std::strcmp(argv[1], "normalize") == 0) {
    char out[SERVER_HOST_LEN] = "";
    if (normalizeServerHost(argv[2], out)) {
      std::printf("ok=1\nhost=%s\n", out);
    } else {
      std::printf("ok=0\n");
    }
    return 0;
  }

  if (argc == 4 && std::strcmp(argv[1], "resolve") == 0) {
    char stored[SERVER_HOST_LEN];
    std::memset(stored, 0xFF, sizeof(stored));
    std::string hex = argv[2];
    for (size_t i = 0; i + 1 < hex.size() && i / 2 < sizeof(stored); i += 2) {
      stored[i / 2] = (char)std::strtoul(hex.substr(i, 2).c_str(), NULL, 16);
    }
    char out[SERVER_HOST_LEN] = "";
    ServerHostSource source = resolveServerHost(stored, argv[3][0] == '1', out);
    const char* name = source == SERVER_HOST_STORED ? "stored"
                     : source == SERVER_HOST_LEGACY ? "legacy" : "default";
    std::printf("source=%s\nhost=%s\n", name, out);
    return 0;
  }

  std::fprintf(stderr, "usage: driver normalize <input> | resolve <hex> <0|1>\n");
  return 2;
}
