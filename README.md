# VHDL Seven-Segment Driver and Logisim Decoder

A BCD to seven-segment decoder written in VHDL after the SN74LS247 chip, and a four-digit display driver built
from four copies of it. I wrote it to practise VHDL beyond the small exercises of a course, and to see how separate
blocks are described on their own and then wired together in a top-level design. Everything is checked with
self-checking testbenches in GHDL. It has only been simulated and has not been run on an FPGA.

The VHDL model describes the chip by its function table and has no gates in it. To see the same chip at gate
level, I also rebuilt it in Logisim Evolution from NAND gates only, with the pinout and the structure of the
logic diagram in the datasheet. That version is described in [Gate-level version in Logisim](#gate-level-version-in-logisim).

## Repository structure

```
rtl/
  ls247.vhd          single-digit decoder, behaves like the SN74LS247
  display4.vhd       four ls247 instances chained for leading zero blanking
tb/
  seg_pkg.vhd        segment table and helper functions shared by the testbenches
  tb_ls247.vhd       testbench for ls247
  tb_display4.vhd    testbench for display4
course/
  mux_4x1.vhd        4-to-1 multiplexer from a course exercise
  tb_mux_4x1.vhd     exhaustive testbench for it
logisim/
  ls247_nand.circ    NAND-only SN74LS247, open it in Logisim Evolution
  design/            scripts that derive, generate and check the circuit
docs/images/         waveform screenshots from GTKWave and the Logisim schematic
Makefile
```

## The ls247 decoder

The decoder follows function table T1 of the Texas Instruments datasheet (document SDLS083). It takes a 4-bit code
on `bcd` and drives seven active-low outputs `seg_n`, where `0` lights a segment. Codes 0 to 9 show the digits
with the tails on 6 and 9 that the LS247 has and the older LS47 does not. Codes 10 to 14 show the special symbols
from the datasheet and 15 is blank.

| Input | Function |
|---|---|
| `bi_n` low | blanks the digit whatever the other inputs are |
| `lt_n` low | lamp test, lights all seven segments |
| `rbi_n` low | blanks the digit if the code is 0, and pulls `rbo_n` low |

The priority is the one given in the notes of table T1. BI wins over the lamp test, and the lamp test wins over
ripple blanking.

On the real chip BI and RBO share one pin that works as an input and as an open-collector output at the same time.
An FPGA pin cannot do that inside the logic, so the model splits it into the input `bi_n` and the output `rbo_n`.

## The display4 driver

`display4` has no logic of its own. It creates four `ls247` instances with a `for ... generate` loop and connects
the `rbo_n` of each digit to the `rbi_n` of the digit on its right. A digit is blanked only when it is zero and
every digit to its left is blank too, so `0042` is shown as `  42` and `0105` as ` 105`. The units digit has its
`rbi_n` tied high so that a value of zero still shows one `0`. The external `rbi_n` input switches leading zero
blanking on (low) or off (high), and `lt_n` and `bi_n` go to all four digits.

The four BCD digits come in on `bcd(15 downto 0)` with the leftmost digit in the top four bits. The outputs are
`seg_n(27 downto 0)`, seven bits per digit in the same order.

## Course exercise

`course/mux_4x1.vhd` is a 4-to-1 multiplexer I wrote while learning VHDL in ELM4070 Microcontroller Based System Design
at Yildiz Technical University (YTU). It is kept as written, apart from a header comment. The testbench next to it was added later and tries all 64
combinations of the data and select inputs.

## Gate-level version in Logisim

![Logisim schematic](docs/images/ls247-nand-logisim-schematic.png)

`logisim/ls247_nand.circ` is the SN74LS247 built in Logisim Evolution 4.1 from NAND gates only. It follows the
same function table T1 as the VHDL model, and the pin numbers next to each pin are the ones of the 16-pin DIP
package (A 7, B 1, C 2, D 6, LT 3, BI/RBO 4, RBI 5, a 13, b 12, c 11, d 10, e 9, f 15, g 14).

I kept the structure of the logic diagram on page 4 of the datasheet and only replaced its gates with NANDs.

- **Input stage.** A, B and C go through a NAND with `LT`, which gives their complements and forces them high
  during a lamp test. D only gets an inverter, as in the TI diagram. A second NAND with the `BI/RBO` node gives
  the true signals, which are forced high when the digit is blanked.
- **Segment logic.** For every segment I wrote down when it is off and minimised that into a sum of products.
  Each product is one NAND, and one more NAND combines them, which is the same as AND gates into an OR. The
  number of products per segment is the same as the number of AND gates in the TI diagram.
- **Output stage.** A NAND wired as an inverter takes the place of the NOR in the TI diagram, and a final
  open-drain NAND (a 74HC03 gate) drives the pin, with a pull-up as the load.
- **Ripple blanking.** A 6-input NAND detects a zero with `RBI` low and `LT` high and pulls the `BI/RBO` node
  low through an open-drain gate. The same node goes back into the input stage, so blanking from outside and
  ripple blanking work through one pin, as on the real chip. Unlike the VHDL model, BI and RBO are not split.

The segment off equations (a prime means the complement):

| Segment | Off when |
|---|---|
| a | CB'A' + D'C'B'A + DB |
| b | CB'A + CBA' + DB |
| c | C'BA' + DC |
| d | CB'A' + CBA + D'C'B'A |
| e | A + CB' |
| f | BA + C'B + D'C'A |
| g | CBA + D'C'B' (this term also needs `LT` high) |

I could not read every crossing in the scanned TI diagram, so I derived the equations from the function table.
The gates are not guaranteed to be the exact ones inside the chip, but the behaviour is the same.

| Gate | Count | Package |
|---|---|---|
| 2-input NAND | 27 | 7 x 74HC00 |
| 3-input NAND | 12 | 4 x 74HC10 |
| 4-input NAND | 3 | 2 x 74HC20 |
| 6-input NAND | 1 | 1 x 74HC30, two inputs tied high |
| 2-input open-drain NAND | 8 | 2 x 74HC03 |

That is 51 gates in 16 packages. The two gates at the bottom of the schematic are a test fixture that pulls
`BI/RBO` low from outside, and they are not part of the decoder.

### Checking it

The circuit file is not drawn by hand. `logisim/design/` holds the scripts that make and check it.

```
design.py        segment equations derived from table T1
netlist.py       NAND gate list and a 128-case check in Python
gen_logisim.py   writes ls247_nand.circ from the gate list
compare.py       compares Logisim's truth table with table T1
check.sh         runs the whole check and renders the schematic
Render.java      draws the circuit to a PNG with Logisim's own drawing code
table.txt        truth table printed by Logisim
```

`netlist.py` simulates the gate list for all 128 combinations of `D C B A`, `LT`, `RBI` and `BI`. `check.sh`
runs Logisim from the command line with `-t table` and compares its truth table with table T1 in the same way.
Both give 128 rows and 0 mismatches. `check.sh` expects Logisim Evolution 4.1 and a Java 21 runtime, whose paths
can be set with `LOGISIM_JAR` and `LS247_JRE`.

To try it by hand, open `ls247_nand.circ`, switch to the poke tool and click the input pins. The display at the
top right shows the digit.

## Requirements

- GHDL, tested with GHDL 6.0.0
- GTKWave, only for looking at the waveforms
- make

The testbenches use VHDL-2008. I ran everything in Kali Linux on an Android phone, with GTKWave on an XFCE desktop
over VNC.

## Usage

```
make test                   # analyze, elaborate and run all testbenches
make wave                   # run the tests and open the display4 waveform in GTKWave
make wave WAVE=tb_ls247     # open another waveform
make clean
```

Output of `make test`

```
tb/tb_ls247.vhd:90:13:@670ns:(report note): ls247: all checks passed
tb/tb_display4.vhd:124:13:@140ns:(report note): display4: all checks passed
course/tb_mux_4x1.vhd:42:13:@640ns:(report note): mux_4x1: all checks passed
```

## Testing

The testbenches compare every output with an expected value and report each mismatch, so a passing run needs
no checking by eye.

- `tb_ls247` makes 66 checks. These are the 16 codes in normal mode, BI low for every code, RBI low with 0 and with
  every other code, the lamp test for every code and the two priority cases.
- `tb_display4` makes 13 checks of the four-digit display with blanking on and off, the lamp test and BI.
- `tb_mux_4x1` checks all 64 input combinations.

The expected segments are written as letters, for example `"acdefg "` for 6, instead of being copied from the
decoder as bit vectors. To make sure the testbenches can fail, I broke each design on purpose in a scratch copy.
I removed the tail of the 6, connected the tens digit of `display4` to the wrong ripple signal and swapped two mux
inputs. Each testbench reported the error.

## Results

The ls247 testbench in GTKWave. `bcd` counts from 0 to F in normal mode, then with BI low, RBI low and the lamp
test. `seg_n` is shown in hex, so `01` is the digit 0 with only segment g off and `7F` is a blank digit.

![ls247 testbench waveform](docs/images/ls247-testbench-waveform.png)

The display4 testbench. Each `seg_n[27:0]` value holds the four digits, for example `FFFE612` for input `0042`
is two blank digits followed by 4 and 2.

![display4 testbench waveform](docs/images/display4-testbench-waveform.png)

## Limitations

- Only simulated. The design has not been synthesized or tried on an FPGA board.
- `display4` drives all 28 segment lines at once, which needs 28 output pins. Real multi-digit displays are usually
  multiplexed so that one decoder serves all digits in turn.
- The outputs are plain logic levels. The chip's open-collector outputs that sink current from the LEDs are not modelled,
  and neither are propagation delays. The Logisim version does model the open-drain outputs and the shared BI/RBO pin.

## Possible improvements

- A multiplexed version that switches one decoder between the four digits with a counter, which is also where the
  multiplexer would find a use
- A binary to BCD converter in front of `display4`
- Running it on an FPGA board with a real display
