uint16_t crc16(const uint8_t *data, size_t len) {
    uint16_t crc = (uint16_t)P_INIT;
    for (size_t i = 0; i < len; i++) {
        crc ^= (uint16_t)((uint16_t)data[i] << 8);
        for (int b = 0; b < 8; b++) {
            crc = (crc & 0x8000u) ? (uint16_t)((crc << 1) ^ P_POLY) : (uint16_t)(crc << 1);
        }
    }
    return (uint16_t)(crc ^ P_XOROUT);
}
