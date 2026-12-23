// Digital-on-top core of the waveform-sampling chip, 1x0p5 slot.
//
// Two hard macros and the glue between them and the pads:
//
//   u_digital  asic_digital_top, taken as is from its own hardened views
//              (digital/asic_digital_top/physical/final_views): the 8-bit
//              parallel Wilkinson controller (synchronous capture, ADR 0010)
//              + 32-bit serial readout.
//   u_analog   wsa_analog_top, the analog top of
//              mixed_signal/analog_layout/Analog_top: every block layout
//              of analog_top placed and wired in one macro (DRC, antenna
//              and LVS clean on its own). Its seven test-access pins
//              (ext_ramp, amon, cmp_out, ramp_sel, amon_sel0/1,
//              cmp_sa_en) are stubs with nothing behind them: the chip
//              nets below reach them and end there.
//
// Interface of Analog_top v7 and later (ADR 0027): the macro makes the
// S2 / S0 / S1 controls of its four cells itself (sample_seq), from the
// count clock and one acquire level:
//
//   acq, ramp_rst, cnt_clk   digital top -> macro, by the same names
//   q[i] of the digital top = test_mode ? ext_q : q_i of the macro
//
// q_i is the latched comparator of cell i (dfxtn_2 on the falling count
// clock); it falls once, at the code. The digital top samples it as data
// on the next rising edge, half a period later.
// test_mode is the specification 7.3 digital test mode: the capture runs
// from the ext_compare pad, independent of the analog crossing. That pad
// is asynchronous, so ext_q is ext_compare through two flops: a rising-
// edge one, then a falling-edge one that gives it the timing of q_i.
//
// Pads (template positions; fig11b names in brackets):
//
//   clk [CLK]           -> digital clk (-> cnt_clk -> analog macro)
//   rst_n [RST_N]       -> digital rst_n
//   input[0] [IN0]  start          input[2] [IN2]  test_mode
//   input[1] [IN1]  shift_en       input[3] [IN3]  ext_compare
//
//   bidir outputs                  bidir inputs
//   [0]  serial_data               [15..22] unused (were samp_top /
//   [1]  data_ready                         samp_bot): off, pull-down on
//   [2]  conversion_busy           [23]     ramp_sel
//   [3]  conversion_done           [24..25] amon_sel[0..1]
//   [4..7] conversion_timeout[0..3] [26]    cmp_sa_en
//   [8]  acq                       [27..43] unused: driver and receiver
//   [9]  unused (was ramp_connect): off     off, pull-down on
//   [10] ramp_rst
//   [11..14] q[0..3], as the capture sees it
//
//   analog[3] [VIN]       asig_5p0 -> u_analog.vin
//   analog[2] [EXT_RAMP]  bi_a ANA -> u_analog.ext_ramp
//   analog[1] [AMON]      bi_a ANA -> u_analog.amon
//   analog[0] [CMP_OUT]   bi_a ANA -> u_analog.cmp_out
//   avdd_pad / avss_pad [AVDD / AVSS] (template bidir[45] / bidir[44])
//
// The four analog pad nets are drawn by librelane/analog_routes.tcl, not
// routed; AVDD/AVSS and the analog macro's DVDD/DVSS straps by
// librelane/power_routes.tcl.

`default_nettype none

module chip_core #(
    parameter NUM_INPUT_PADS,
    parameter NUM_BIDIR_PADS
    )(
    `ifdef USE_POWER_PINS
    inout  wire VDD,
    inout  wire VSS,
    inout  wire AVDD,
    `endif

    input  wire clk,       // conversion clock, 20 MHz
    input  wire rst_n,     // reset (active low)

    input  wire [NUM_INPUT_PADS-1:0] input_in,
    output wire [NUM_INPUT_PADS-1:0] input_pu,
    output wire [NUM_INPUT_PADS-1:0] input_pd,

    input  wire [NUM_BIDIR_PADS-1:0] bidir_in,
    output wire [NUM_BIDIR_PADS-1:0] bidir_out,
    output wire [NUM_BIDIR_PADS-1:0] bidir_oe,
    output wire [NUM_BIDIR_PADS-1:0] bidir_cs,
    output wire [NUM_BIDIR_PADS-1:0] bidir_sl,
    output wire [NUM_BIDIR_PADS-1:0] bidir_ie,
    output wire [NUM_BIDIR_PADS-1:0] bidir_pu,
    output wire [NUM_BIDIR_PADS-1:0] bidir_pd,

    inout  wire vin,
    inout  wire ext_ramp,
    inout  wire amon,
    inout  wire cmp_out,

    output wire [2:0] ana_a,
    output wire [2:0] ana_oe,
    output wire [2:0] ana_cs,
    output wire [2:0] ana_sl,
    output wire [2:0] ana_ie,
    output wire [2:0] ana_pu,
    output wire [2:0] ana_pd,
    output wire [2:0] ana_pdrv0,
    output wire [2:0] ana_pdrv1
);
    localparam N_OUT = 15;  // bidir[14:0] outputs
    localparam N_FREE = 8;  // bidir[22:15] unused since the acq interface
    localparam N_IN  = 4;   // bidir[26:23] inputs

    // west inputs
    wire start       = input_in[0];
    wire shift_en    = input_in[1];
    wire test_mode   = input_in[2];
    wire ext_compare = input_in[3];

    assign input_pu = '0;
    assign input_pd = '0;

    // bidir inputs
    wire       ramp_sel  = bidir_in[23];
    wire [1:0] amon_sel  = bidir_in[25:24];
    wire       cmp_sa_en = bidir_in[26];

    // the digital top
    wire       acq, ramp_rst, cnt_clk;
    wire       serial_data, data_ready, conversion_busy, conversion_done;
    wire [3:0] conversion_timeout;
    wire [3:0] q;           // latched comparators of the macro
    wire [3:0] q_capture;   // what the digital top samples

    // test input: synchronizer, then the falling-edge launch of a real q
    logic ext_meta, ext_q;
    always_ff @(posedge clk or negedge rst_n)
        if (!rst_n) ext_meta <= 1'b1;
        else        ext_meta <= ext_compare;
    always_ff @(negedge clk or negedge rst_n)
        if (!rst_n) ext_q <= 1'b1;
        else        ext_q <= ext_meta;

    assign q_capture = test_mode ? {4{ext_q}} : q;

    asic_digital_top u_digital (
        `ifdef USE_POWER_PINS
        .VDD                (VDD),
        .VSS                (VSS),
        `endif
        .clk                (clk),
        .rst_n              (rst_n),
        .start              (start),
        .q                  (q_capture),
        .shift_en           (shift_en),
        .acq                (acq),
        .ramp_rst           (ramp_rst),
        .cnt_clk            (cnt_clk),
        .serial_data        (serial_data),
        .data_ready         (data_ready),
        .conversion_busy    (conversion_busy),
        .conversion_done    (conversion_done),
        .conversion_timeout (conversion_timeout)
    );

    // the analog top
    wsa_analog_top u_analog (
        `ifdef USE_POWER_PINS
        .dvdd      (VDD),
        .dvss      (VSS),
        .avdd      (AVDD),
        .avss      (VSS),
        `endif
        .vin       (vin),
        .ext_ramp  (ext_ramp),
        .amon      (amon),
        .cmp_out   (cmp_out),
        .acq       (acq),
        .ramp_rst  (ramp_rst),
        .cnt_clk   (cnt_clk),
        .q0        (q[0]),
        .q1        (q[1]),
        .q2        (q[2]),
        .q3        (q[3]),
        .ramp_sel  (ramp_sel),
        .amon_sel0 (amon_sel[0]),
        .amon_sel1 (amon_sel[1]),
        .cmp_sa_en (cmp_sa_en)
    );

    // bidir outputs
    wire [N_OUT-1:0] outs = {q_capture, ramp_rst, 1'b0, acq,
                             conversion_timeout, conversion_done,
                             conversion_busy, data_ready, serial_data};
    localparam [N_OUT-1:0] OUT_ON = ~(15'd1 << 9);   // bidir[9] is unused
    localparam N_USED = N_OUT + N_FREE + N_IN;

    assign bidir_out = {{(NUM_BIDIR_PADS-N_OUT){1'b0}}, outs};
    assign bidir_oe  = {{(NUM_BIDIR_PADS-N_OUT){1'b0}}, OUT_ON};
    assign bidir_ie  = {{(NUM_BIDIR_PADS-N_USED){1'b0}}, {N_IN{1'b1}},
                        {N_FREE{1'b0}}, {N_OUT{1'b0}}};
    assign bidir_pd  = {{(NUM_BIDIR_PADS-N_USED){1'b1}}, {N_IN{1'b0}},
                        {N_FREE{1'b1}}, ~OUT_ON};
    assign bidir_pu  = '0;
    assign bidir_cs  = '0;
    assign bidir_sl  = '0;

    // bi_a analog pads: digital driver off, receiver off, no pulls
    assign ana_a     = '0;
    assign ana_oe    = '0;
    assign ana_cs    = '0;
    assign ana_sl    = '0;
    assign ana_ie    = '0;
    assign ana_pu    = '0;
    assign ana_pd    = '0;
    assign ana_pdrv0 = '0;
    assign ana_pdrv1 = '0;

    logic _unused;
    assign _unused = &{bidir_in[NUM_BIDIR_PADS-1:N_USED],
                       bidir_in[N_OUT+N_FREE-1:0]};

endmodule

`default_nettype wire
