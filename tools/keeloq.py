from secrets_loader import load_secrets, get_int, get_int_list

_secrets = load_secrets()

MFG_KEY = get_int(_secrets, "bft_mfg_key")

SERIAL   = get_int(_secrets, "orig_remote_serial")
SEED     = get_int(_secrets, "orig_remote_seed")
EXPECTED_BTN = 0x4
CAPTURES = get_int_list(_secrets, "orig_remote_captures")

NLF = 0x3A5C742E

def bit(x, n):
    return (x >> n) & 1

def g5(x, a, b, c, d, e):
    return bit(x, a) | (bit(x, b) << 1) | (bit(x, c) << 2) | (bit(x, d) << 3) | (bit(x, e) << 4)

def keeloq_encrypt(x, key):
    for r in range(528):
        nlf = (NLF >> g5(x, 1, 9, 20, 26, 31)) & 1
        msb = bit(x, 0) ^ bit(x, 16) ^ bit(key, r & 63) ^ nlf
        x = ((x >> 1) | (msb << 31)) & 0xFFFFFFFF
    return x

def keeloq_decrypt(x, key):
    for r in range(528):
        nlf = (NLF >> g5(x, 0, 8, 19, 25, 30)) & 1
        lsb = bit(x, 31) ^ bit(x, 15) ^ bit(key, (527 - r) & 63) ^ nlf
        x = ((x << 1) & 0xFFFFFFFF) | lsb
    return x

# 32-bit Secure Learning key derivation (Microchip TB001)
key_high   = keeloq_decrypt(SERIAL & 0x0FFFFFFF, MFG_KEY)
key_low    = keeloq_decrypt(SEED, MFG_KEY)
device_key = (key_high << 32) | key_low

print(f"Derived device_key: 0x{device_key:016X}\n")

counters = []
for i, enc in enumerate(CAPTURES):
    plain = keeloq_decrypt(enc, device_key)
    btn   = (plain >> 28) & 0xF
    disc  = (plain >> 16) & 0xFFF
    cnt   = plain & 0xFFFF
    ok    = "OK" if btn == EXPECTED_BTN else "MISMATCH"
    reenc = keeloq_encrypt(plain, device_key)
    print(f"#{i}: enc=0x{enc:08X} -> btn=0x{btn:X} disc=0x{disc:03X} cnt={cnt} (0x{cnt:04X}) [{ok}] roundtrip={'PASS' if reenc == enc else 'FAIL'}")
    counters.append(cnt)

print(f"\nCounter deltas: {[counters[i+1] - counters[i] for i in range(len(counters)-1)]}")
print(f"Use bft_init_counter: '{counters[-1] + 1}' and bft_disc: '0x{((keeloq_decrypt(CAPTURES[-1], device_key) >> 16) & 0xFFF):03X}'")