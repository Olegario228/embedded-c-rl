uint8_t crc8(const uint8_t *data, size_t len) {
    uint8_t crc = (uint8_t)P_INIT;
    for (size_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int b = 0; b < 8; b++) {
            crc = (crc & 0x80u) ? (uint8_t)((crc << 1) ^ P_POLY) : (uint8_t)(crc << 1);
        }
    }
    return crc;
}
