from secrets_loader import load_secrets, get_int

_secrets = load_secrets()

DEVICE_KEY = get_int(_secrets, "recal_device_key")
ENC = get_int(_secrets, "recal_capture")

NLF = 0x3A5C742E
x = ENC
for r in range(528):
    g = (((x >> 0) & 1) | (((x >> 8) & 1) << 1) | (((x >> 19) & 1) << 2)
       | (((x >> 25) & 1) << 3) | (((x >> 30) & 1) << 4))
    lsb = ((x >> 31) & 1) ^ ((x >> 15) & 1) ^ ((DEVICE_KEY >> ((527 - r) & 63)) & 1) ^ ((NLF >> g) & 1)
    x = ((x << 1) & 0xFFFFFFFF) | lsb

btn  = (x >> 28) & 0xF
disc = (x >> 16) & 0xFFF
cnt  = x & 0xFFFF
print(f"btn=0x{btn:X} disc=0x{disc:03X} current_cnt={cnt} -> set bft_init_counter: '{(cnt + 1) & 0xFFFF}'")