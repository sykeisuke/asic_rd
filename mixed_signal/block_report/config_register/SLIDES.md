# The configuration register: a proposal, step by step

**The register is not in the chip.** It is RTL, simulated (20 of 20 checks)
with an **earlier version of the digital block** (ports `compare_high`,
`acquire`, `ramp_connect`, `ramp_reset`, Gray-code capture) and mapped to the
3.3 V cell library. It has not been moved to the digital block now in the chip
(ports `q`, `acq`, `ramp_rst`, `cnt_clk`, synchronous capture), and nothing
physical was done.

Eighteen slides: [config_register_slides.pdf](config_register_slides.pdf)

<!--
Sources (not shown on the slides). Numbers are read from data/, written by extract.py from
  runs/config-register/20261222T010749Z    RTL benches + GF180 synthesis, 20/20 PASS, and its waveform.
  The run and the register's RTL (mixed_signal/config_register) are local, on the earlier digital block.
Chip facts (data/record.json "chip"): chip_integration/src/chip_core.sv (pads, test_mode, macro pins);
  digital/asic_digital_top/physical/final_views/metrics.csv (108 flip-flops, 37.0 %);
  digital/parallel_wilkinson_controller (10 clocks from acq to the ramp); specification 5.2, 5.4;
  docs/VERIFICATION_MATRIX.md (3.335 V at a 3.6 V supply, waived; sequencer gaps 0.20-0.96 ns).
Every 64-bit word on a slide is built by gk.word() from the field map.
Not simulation: the 4-bit example, the symptom table (reasoning), the bench set-up (a proposal; 1 MHz is an
assumption), the driver code (run against a Python model of the register, not on hardware).
On the slides "ramp-release delay" = CONNECT_CYCLES, "ramp end" = CNT_STOP, "pad select" = CMP_SRC,
"the pad" = ext_compare, "capture i" = compare_high[i], "monitor pad" = DMON0 / DMON1.
Rebuild from mixed_signal/block_report: python make_all.py config_register/ ; python config_register/make_pdf.py
-->

## 1. Why

![](fig/config_register_slide01_why.png)

**Settings we can change after fabrication**

- Today's chip has 4 control inputs with a function, 14 outputs, 4 select
  pads that end on stubs in the analog macro, and 26 pads that do nothing.
- Three things are fixed in the silicon: the ramp-release delay (10 clocks,
  the least the analog macro needs), the ramp end (count 255), and the
  choice of comparator source (the pad replaces all four cells or none).
- A configuration register is a shift register: three wires from the board
  fill 64 flip-flops, and each flip-flop's output is a wire in the logic.
- 8 of the idle pads become 64 settings and 32 read-back bits.

## 2. A 4-bit example

![](fig/config_register_slide02_toy.png)

**How a word gets into the chip**

- Two rows of flip-flops: the top row (the chain) moves the bits, the bottom
  row (the active register) is what the chip uses.
- Sending 0101: bit 0 first, one bit per clock. After 4 clocks the chain
  holds the word and the chip still uses the old one.
- One clock with LOAD copies the whole word down. One clock with CAP copies
  the active word back into the chain so it can be shifted out and checked.
- The chip's register is the same with 96 flip-flops: 64 settings and 32
  read-only status bits.

## 3. Where it sits

![](fig/config_register_slide03_where.png)

**Pads, digital block, analog macro**

- The register is inside the digital block. It drives the controller (delay,
  ramp end), the per-cell pad-or-comparator mux and a monitor mux.
- New pads: five register inputs, one register output, two monitor outputs.
- The select bits for the analog side reach the macro's four select pins,
  which are stubs: nothing happens there.
- Only the digital block is rebuilt. The register adds 163 flip-flops, counted
  on the earlier digital block (152 to 315); the present one has 108. The
  analog macro does not change.

## 4. One real write

![](fig/config_register_slide04_write.png)

**Set the ramp-release delay to 2 clocks**

- Seven steps: CFG_EN high, build the word, 32 zero clocks, 64 data clocks,
  LOAD, CAP, 96 clocks of read-back.
- The word is the default with one field changed: 0x0000_0000_00FF_C200.
- In the simulation the delay field changes at the LOAD edge and at no other
  time; the read-back starts with the ID.
- 194 clocks in all, 0.2 ms at a 1 MHz register clock.

## 5. The pins

![](fig/config_register_slide04b_pins.png)

**Six pins run the register, two more show internal signals**

- CFG_SCK is the shift clock and CFG_SDI the data: one bit enters the chain
  on each rising clock edge. CFG_SDO is the bit leaving the chain.
- CFG_LOAD, high for one clock, makes the shifted word the active word.
  CFG_CAP, high for one clock, copies the active word and the status into the
  chain so it can be shifted out and checked.
- CFG_EN decides who is in control: low gives the default word, high
  lets the register drive the chip.
- DMON0 and DMON1 are outputs. Two fields of the register choose which of 16
  internal signals each one shows (clock divided by 16, controller state,
  each cell's comparator output, ramp reset).
- The zoom shows the end of a write: the last bits shift in, the LOAD edge
  changes the delay field from 10 to 2, the CAP edge starts the read-back.

## 6. The word

![](fig/config_register_slide05_word.png)

**64 bits, each field one setting**

- Nine fields are built and simulated: pad select per cell, two hold bits,
  ramp-release delay, ramp end, drain, fixed frame, two monitor selects.
- Eight bits are analog selects that end on stubs; twenty are for circuits
  inside the analog blocks that are not built.
- A word is always the default with fields changed; the table gives six.
- The 32 status bits read the ID, the controller state, which cells
  captured or timed out, the four comparator outputs and the counter.
- The drain field has no use in the present digital block, which needs one clock.

## 7. Safe by default

![](fig/config_register_slide06_default.png)

**With CFG_EN low it is the normal chip**

- While CFG_EN is low every setting flip-flop is held in
  its default, with no clock, and writes are ignored.
- Simulated: a test word is loaded, CFG_EN goes low, the word is back to the
  default at once and the next conversion gives 16, 20, 27, 200.
- Three ways back: CFG_EN low, a reset pulse, or the existing test_mode pad.
- The pull-downs on the register pads are a chip-glue change, not made yet.

## 8. Simulated with the earlier digital block

![](fig/config_register_slide06b_sim.png)

**Untouched, it converts as before; with a bit set, a pad takes over one cell**

- Register untouched: the four codes are 16, 20, 27, 200, the same frame as
  the digital block gives without the register.
- With the delay at 10, every output equals the earlier digital block without
  the register at every clock: 282 clocks, 0 differences.
- One comparator replaced: cell 1 is clocked from the pad and reads 100, the
  other three convert normally. With all four from the pad, the codes equal
  the count at the pad's edge from 0 to 254.
- 20 of 20 checks pass. This is RTL simulation: the bench stands in for the
  analog macro, no timing was run, and the register is not in the chip.

## 9. Test 1: is the chip alive?

![](fig/config_register_slide07_alive.png)

**Read the ID, then ask for the fixed frame**

- CAP for one clock, read 8 bits: 1 0 1 0 0 1 0 1 = 0xA5. This needs no
  20 MHz clock, no write and no analog side.
- SER_PAT = 1 and a start pulse put 0xA5C33C5A on the serial port without a
  conversion.
- Each answer proves one thing: the register pads and chain, the presets,
  the load path, and then the clock in the core and the serial port.

## 10. Test 2: the digital path alone

![](fig/config_register_slide08_digital.png)

**A pad plays the four comparators**

- CMP_SRC = 1111: the ext_compare pad clocks all four captures. Drop it N
  clocks after ramp_reset falls and the four codes are N.
- Simulated for 0, 1, 16, 128 and 254; held high it gives 255 four times
  with four timeouts.
- After this test every wrong code is an analog fault.
- The present chip does this for all four cells with the test_mode pad. There
  the pad first passes two flip-flops, so a code is one count higher.

## 11. Test 3: one cell reads 255

![](fig/config_register_slide09_cell.png)

**One bit separates "cell broken" from "logic broken"**

- The board sees 16, 20, 255, 200 and a timeout on cell 2.
- CMP_SRC = 0100 gives cell 2 the pad: it reads 100, no timeout. Its counter
  channel and its byte in the frame are good.
- The fault is in cell 2's switches, comparator or latch. The other three
  cells go on measuring with the bit left set.

## 12. Example: the ramp did not come

![](fig/config_register_slide09b_ramp.png)

**Four steps from "every code is 255" to measuring again**

- What the board sees: the ramp never rises, so no comparator decides. All
  four codes are 255 and all four timeout flags are set.
- Step 1 and 2: read the register ID, then set the pad-select bits so a pad
  replaces the four comparators. The codes read 100 four times, so counter,
  capture and serial port work. The fault is on the analog side.
- Step 3: hold the cells in track, release the ramp alone and watch it on the
  monitor pad. Flat means the ramp current source or its reset switch; a good
  ramp sends us to the bias and the reference next.
- Step 4: select the external ramp pad and run the conversions on a ramp from
  the board. The cells, comparators and capture can still be measured.
- Panels 1 and 2 are simulated. Steps 3 and 4 need the monitor buffer and the
  ramp switch, which are planned and not simulated.

## 13. Test 4: two timings

![](fig/config_register_slide10_knobs.png)

**The ramp-release delay and the ramp end**

- Delay: the ramp's start level needs 300 ns after the last cell is
  connected, at least 10 clocks. The chip has 10, fixed (the minimum); the register gives 1
  to 63 with 10 as default. On the bench, sweep it and find where the codes
  stop moving.
- Ramp end: at a 3.6 V supply the sampled plate is simulated at 3.335 V,
  above the 3.3 V limit (waived). A lower ramp end stops the ramp earlier;
  inputs that would cross later read 255.
- The waveforms are the controller in RTL. What the settings do to the
  analog macro is not simulated.
- In the present digital block the delay includes the four sampling clocks, so
  5 is the shortest.

## 14. What it changes in the test

![](fig/config_register_slide11_effect.png)

**Symptom by symptom: the chip now, with the register, and what still needs an analog circuit**

- The register separates a digital fault from an analog one, takes one cell
  out while three keep measuring, and makes two timings adjustable.
- It does not show an analog voltage: the ramp, the references and the bias
  on a pad need the test circuits that are not designed.

## 15. Limits

![](fig/config_register_slide12_limits.png)

**What the register cannot do on this chip**

- Bits with nothing behind them: the seven test pins of the macro are
  stubs, the macro has no monitor taps, and twenty bits have no circuit.
- Limits of the method: digital levels only; sub-nanosecond switch gaps are
  not visible at a pad; write and read only while the controller is idle.
- Not verified: RTL simulation only, the bench stands in for the analog
  macro, and bench and RTL were written for the earlier digital block.

## 16. Bench set-up

![](fig/config_register_slide13_setup.png)

**What is connected to what when the chip comes back**

- A controller board (FPGA or microcontroller, 3.3 V pins) drives five
  register wires and reads one, next to the clock, reset, start and serial
  read-out it needs anyway.
- A scope on the two monitor pads, a source on the analog input, three
  supplies with current read-out.
- With pull-downs added on the pads, the chip runs normally with these wires off.
- A proposal: the evaluation board is not designed.

## 17. The driver

![](fig/config_register_slide14_driver.png)

**Five short functions, and a first session**

- clock, shift, cfg_write, cfg_read, cfg_set: the same sequence as the
  tasks of the RTL bench, run here against a model of the register.
- First session: default conversion, read the ID, fixed frame, pad capture,
  back to the default for the first analog result, then the delay sweep.
- Steps 1 to 3 need no analog side.

## 18. What is left

![](fig/config_register_slide15_left.png)

**Done, not done, and four decisions**

- Done: RTL, 20 of 20 checks, 1183 cells and 315 flip-flops after mapping.
- Not done: the move to the present digital block (ports and capture), chip glue with the 8 pads and pull-downs, timing with the
  register clock as its own clock, the digital macro's place and route, the
  chip rebuild, the specification revision and decision record.
- Decisions: which bits go in, which pads, the analog monitor select width
  (3 bits against 2 pins), and tying the missing monitor taps low.
