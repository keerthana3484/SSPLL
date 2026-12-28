// Synthesizable Programmable Digital PI Loop Filter (DLF) for Hybrid SSPLL
//
// Equations:
//   I[n] = I[n-1] + (v[n] >>> ki_sh)
//   u[n] = (v[n] >>> kp_sh) + I[n]
//
// Fixed-Point Representation:
//   Internal datapath uses 26-bit signed Q14.12 format:
//     - 1 sign bit + 13 integer bits (range [-8192, +8191]) + 12 fractional bits
//     - 12 fractional bits resolve Ki = 2^-12 (NARROW mode) without truncation loss
//     - Guard bits prevent intermediate overflow prior to saturation
//   Output `u` is rounded and saturated to 12-bit signed [-2048, +2047].

module dlf (
    input  wire               clk,    // System / reference clock (100 MHz)
    input  wire               rst,    // Synchronous active-high reset
    input  wire               en,     // Clock enable (active-high)
    input  wire signed [7:0]  v,      // Signed 8-bit ADC phase-error input [-128, +127]
    input  wire        [2:0]  kp_sh,  // Proportional right-shift (WIDE=2, MED=3, NAR=5)
    input  wire        [3:0]  ki_sh,  // Integral right-shift     (WIDE=7, MED=9, NAR=12)
    output reg  signed [11:0] u       // Signed 12-bit DCO control word [-2048, +2047]
);

    // Q14.12 saturation bounds corresponding to [-2048, +2047]
    localparam signed [25:0] Q_MIN = -26'sd8388608; // -2048 * 2^12
    localparam signed [25:0] Q_MAX =  26'sd8384512; // +2047 * 2^12
    localparam signed [25:0] HALF_LSB = 26'sd2048;  // 2^11 for rounding

    // Internal integrator register (Q14.12)
    reg signed [25:0] i_acc;

    // Combinational datapath signals (all explicitly signed)
    wire signed [25:0] v_q14_12;
    wire signed [25:0] p_term;
    wire signed [25:0] i_term;
    wire signed [25:0] i_sum;
    reg  signed [25:0] i_next;
    wire signed [25:0] u_sum;
    wire signed [25:0] u_rounded;
    reg  signed [11:0] u_sat;

    // Sign-extend 8-bit input `v` and shift left by 12 bits into Q14.12
    assign v_q14_12 = $signed({{6{v[7]}}, v, 12'b0});

    // Arithmetic right shifts for programmable Kp and Ki
    assign p_term = v_q14_12 >>> kp_sh;
    assign i_term = v_q14_12 >>> ki_sh;

    // Accumulate integral term
    assign i_sum = i_acc + i_term;

    // Anti-windup saturation on integrator state
    always @(*) begin
        if (i_sum > Q_MAX) begin
            i_next = Q_MAX;
        end else if (i_sum < Q_MIN) begin
            i_next = Q_MIN;
        end else begin
            i_next = i_sum;
        end
    end

    // Combine proportional and saturated integral terms, then round to integer
    assign u_sum     = p_term + i_next;
    assign u_rounded = (u_sum + HALF_LSB) >>> 12;

    // Saturate final output to signed 12-bit [-2048, +2047]
    always @(*) begin
        if (u_rounded > 26'sd2047) begin
            u_sat = 12'sd2047;
        end else if (u_rounded < -26'sd2048) begin
            u_sat = -12'sd2048;
        end else begin
            u_sat = u_rounded[11:0];
        end
    end

    // Synchronous reset and enable registers
    always @(posedge clk) begin
        if (rst) begin
            i_acc <= 26'sd0;
            u     <= 12'sd0;
        end else if (en) begin
            i_acc <= i_next;
            u     <= u_sat;
        end
    end

endmodule
