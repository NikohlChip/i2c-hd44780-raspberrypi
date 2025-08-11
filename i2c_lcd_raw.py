# i2c_lcd_raw.py
import smbus2
from time import sleep

class I2cHd44780:
    """
    PCF8574 ←I2C→ RPi, PCF8574 →(RS,RW,E,BL,D4..D7)→ HD44780
    assuming standard pin allocation:
      P0=RS, P1=RW, P2=E, P3=BL(backlight), P4=D4, P5=D5, P6=D6, P7=D7
    """
    def __init__(self, i2c_bus=1, addr=0x26, cols=16, rows=4, backlight=True,　#use i2cdetect or the such for addr (i2c address)
                 row_offsets=(0x00, 0x40, 0x10, 0x50)):
        self.bus = smbus2.SMBus(i2c_bus)
        self.addr = addr
        self.cols = cols
        self.rows = rows
        self.bl = 0x08 if backlight else 0x00
        self.row_offsets = row_offsets

        # initialize in 4bit
        self._write_raw(0x00)          # all LOW
        sleep(0.02)                    # >15ms
        self._write4bits(0x03<<4)      # 8bit
        sleep(0.005)
        self._write4bits(0x03<<4)
        sleep(0.005)
        self._write4bits(0x03<<4)
        sleep(0.001)
        self._write4bits(0x02<<4)      # 4bit

        # Function Set: 4bit, 2lines(=multi), 5x8
        self.command(0x28)
        # Display ON, Cursor OFF, Blink OFF
        self.command(0x0C)
        # Entry Mode: increment, no shift
        self.command(0x06)
        self.clear()

    # low layer I/O ---------------------------------------------
    def _write_raw(self, data):
        self.bus.write_byte(self.addr, data | self.bl)

    def _pulse_enable(self, data):
        self._write_raw(data | 0x04)   # E=1 (P2)
        sleep(0.0005)
        self._write_raw(data & ~0x04)  # E=0
        sleep(0.0001)

    def _write4bits(self, data):
        self._write_raw(data)
        self._pulse_enable(data)

    def send(self, value, rs):
        high = (value & 0xF0) | (0x01 if rs else 0x00)  # RS=P0
        low  = ((value << 4) & 0xF0) | (0x01 if rs else 0x00)
        self._write4bits(high)
        self._write4bits(low)

    def command(self, cmd):
        self.send(cmd, rs=0)

    def write_char(self, ch):
        self.send(ch if isinstance(ch, int) else ord(ch), rs=1)

    # high layer ---------------------------------------------
    def clear(self):
        self.command(0x01)
        sleep(0.002)

    def home(self):
        self.command(0x02)
        sleep(0.002)

    def set_ddram_addr(self, addr):
        self.command(0x80 | (addr & 0x7F))

    def set_cursor(self, row, col=0):
        base = self.row_offsets[row]
        self.set_ddram_addr(base + col)

    def write(self, s):
        for ch in s:
            self.write_char(ch)

    def write_line(self, row, text):
        text = (text[:self.cols]).ljust(self.cols)
        self.set_cursor(row, 0)
        self.write(text)

    def backlight(self, on: bool):
        self.bl = 0x08 if on else 0x00
        self._write_raw(0x00)  # dummy
