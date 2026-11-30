uint8_t bin_to_bcd(uint8_t value) { return (uint8_t)(((value / 10u) << 4) | (value % 10u)); }
uint8_t bcd_to_bin(uint8_t bcd) { return (uint8_t)((bcd >> 4) * 10u + (bcd & 0x0Fu)); }
