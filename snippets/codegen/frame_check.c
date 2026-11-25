/* Build one frame per input line "type seq payload-hex" (a lone "-" is an empty payload)
   with the generated header and print it in hex: header, payload, then the CRC-16 over
   both, as the firmware does. */
#include <stdio.h>
#include <string.h>

#include "frame_gen.h"

static uint16_t crc16(const uint8_t *p, size_t n)
{
    uint16_t crc = CRC16_INIT;
    while (n--) {
        crc = (uint16_t)((crc << 8) ^ crc16_table[(crc >> 8) ^ *p++]);
    }
    return crc;
}

int main(void)
{
    char hex[1024];
    unsigned type, seq;
    printf("sizeof header %zu telemetry %zu\n", sizeof(frame_header_t),
           sizeof(telemetry_t));
    while (scanf("%x %u %1023s", &type, &seq, hex) == 3) {
        uint8_t buf[sizeof(frame_header_t) + 512 + 2];
        size_t n = strcmp(hex, "-") ? strlen(hex) / 2 : 0;
        frame_header_t h = {.type = (uint8_t)type, .seq = (uint8_t)seq,
                            .length = (uint16_t)n};
        memcpy(buf, &h, sizeof h);
        for (size_t i = 0; i < n; i++) {
            unsigned b;
            sscanf(&hex[2 * i], "%2x", &b);
            buf[sizeof h + i] = (uint8_t)b;
        }
        uint16_t crc = crc16(buf, sizeof h + n);
        memcpy(&buf[sizeof h + n], &crc, sizeof crc);
        for (size_t i = 0; i < sizeof h + n + sizeof crc; i++) {
            printf("%02x", buf[i]);
        }
        printf("\n");
    }
    return 0;
}
