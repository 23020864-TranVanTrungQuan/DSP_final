"""Kiểm tra board có trả lời không. Chạy: python test_stm32.py COM3"""
import struct
import sys
import time

import serial

port = sys.argv[1] if len(sys.argv) > 1 else "COM3"
with serial.Serial(port, 115200, timeout=3) as ser:
    time.sleep(0.2)
    ser.reset_input_buffer()
    n = 16
    ser.write(struct.pack("<4sHB", b"ECG2", n, 0xC7) + bytes(4 * n))
    data = ser.read(10 + 4 * n + 2)

print(f"Nhận được {len(data)} byte (cần 76)")
print(data[:16])
if len(data) == 76 and data[:4] == b"RES2":
    print("KẾT QUẢ: board trả lời ĐÚNG")
elif not data:
    print("KẾT QUẢ: board KHÔNG trả lời gì")
else:
    print("KẾT QUẢ: board trả lời SAI hoặc thiếu (có thể đang chạy firmware khác)")