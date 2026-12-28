`timescale 1ns / 1ps

// Comprehensive self-checking Verilog testbench for dlf.v (Stage 6: Tests 1-8)
module dlf_tb;

    reg               clk;
    reg               rst;
    reg               en;
    reg  signed [7:0] v;
    reg         [2:0] kp_sh;
    reg         [3:0] ki_sh;
    wire signed [11:0] u;

    integer pass_count;
    integer fail_count;
    integer cyc;

    dlf dut (
        .clk   (clk),
        .rst   (rst),
        .en    (en),
        .v     (v),
        .kp_sh (kp_sh),
        .ki_sh (ki_sh),
        .u     (u)
    );

    // 100 MHz clock (10 ns period)
    initial clk = 1'b0;
    always #5 clk = ~clk;

    task check_u;
        input signed [11:0] expected;
        input [8*64-1:0] test_name;
        begin
            if (u === expected) begin
                pass_count = pass_count + 1;
                $display("[PASS] %0s | expected=%0d actual=%0d", test_name, expected, u);
            end else begin
                fail_count = fail_count + 1;
                $display("[FAIL] %0s | expected=%0d actual=%0d", test_name, expected, u);
                $fatal(1, "Verification failed on %0s", test_name);
            end
        end
    endtask

    task step_clk;
        input signed [7:0] v_in;
        begin
            v = v_in;
            @(posedge clk);
            #1;
        end
    endtask

    initial begin
        $dumpfile("../results/waveforms/dlf_tb.vcd");
        $dumpvars(0, dlf_tb);

        pass_count = 0;
        fail_count = 0;

        // -----------------------------------------------------------------
        // TEST 1: RESET
        // -----------------------------------------------------------------
        rst   = 1'b1;
        en    = 1'b0;
        v     = 8'sd64;
        kp_sh = 3'd3;
        ki_sh = 4'd9;
        @(posedge clk); #1;
        check_u(12'sd0, "TEST1_reset_cycle1");
        @(posedge clk); #1;
        check_u(12'sd0, "TEST1_reset_cycle2");
        if (dut.i_acc !== 26'sd0) begin
            $display("[FAIL] TEST1_i_acc_cleared | expected=0 actual=%0d", dut.i_acc);
            $fatal(1, "Integrator not cleared on reset");
        end else begin
            pass_count = pass_count + 1;
            $display("[PASS] TEST1_i_acc_cleared | i_acc=0");
        end

        // -----------------------------------------------------------------
        // TEST 2: ENABLE / DISABLE HOLD
        // -----------------------------------------------------------------
        rst = 1'b0;
        en  = 1'b1;
        kp_sh = 3'd3; // Kp = 2^-3
        ki_sh = 4'd9; // Ki = 2^-9
        step_clk(8'sd64); // P = 8, I = 64/512 = 0.125 -> u = 8
        check_u(12'sd8, "TEST2_enable_updates_u");

        en = 1'b0;
        step_clk(8'sd127); // Should hold previous state (u=8)
        check_u(12'sd8, "TEST2_disable_holds_u_1");
        step_clk(-8'sd128); // Still disabled -> must hold u=8
        check_u(12'sd8, "TEST2_disable_holds_u_2");

        // -----------------------------------------------------------------
        // TEST 3: PROPORTIONAL PATH (pos, neg, zero across kp_sh)
        // -----------------------------------------------------------------
        // Reset first so I=0
        rst = 1'b1; en = 1'b1; step_clk(8'sd0);
        rst = 1'b0;
        // WIDE kp_sh=2 (2^-2), v=+32 -> P=+8, I=32/128=0.25 -> u=8
        kp_sh = 3'd2; ki_sh = 4'd7;
        step_clk(8'sd32);
        check_u(12'sd8, "TEST3_prop_wide_pos");

        // Reset, test negative: WIDE kp_sh=2, v=-32 -> P=-8, I=-0.25 -> u=-8
        rst = 1'b1; step_clk(8'sd0); rst = 1'b0;
        step_clk(-8'sd32);
        check_u(-12'sd8, "TEST3_prop_wide_neg");

        // Reset, test zero: v=0 -> u=0
        rst = 1'b1; step_clk(8'sd0); rst = 1'b0;
        step_clk(8'sd0);
        check_u(12'sd0, "TEST3_prop_zero");

        // -----------------------------------------------------------------
        // TEST 4: INTEGRAL PATH (repeated pos, repeated neg, retention)
        // -----------------------------------------------------------------
        // WIDE ki_sh=7 (2^-7). Apply v=64 for 4 cycles: I = 4 * (64/128) = 2.0.
        // Then apply v=0 -> P=0, I=2.0 -> u=2 (verifies integral retention)
        rst = 1'b1; step_clk(8'sd0); rst = 1'b0;
        kp_sh = 3'd2; ki_sh = 4'd7;
        for (cyc = 0; cyc < 4; cyc = cyc + 1) begin
            step_clk(8'sd64);
        end
        step_clk(8'sd0);
        check_u(12'sd2, "TEST4_integral_pos_retention");

        // Apply v=-64 for 8 cycles: I = 2.0 - 8 * 0.5 = -2.0. Then v=0 -> u=-2
        for (cyc = 0; cyc < 8; cyc = cyc + 1) begin
            step_clk(-8'sd64);
        end
        step_clk(8'sd0);
        check_u(-12'sd2, "TEST4_integral_neg_retention");

        // -----------------------------------------------------------------
        // TEST 5: ALL CONFIGURATIONS (NARROW, MEDIUM, WIDE)
        // -----------------------------------------------------------------
        // NARROW: kp_sh=5 (2^-5), ki_sh=12 (2^-12), v=64 -> P=2, I=64/4096 -> u=2
        rst = 1'b1; step_clk(8'sd0); rst = 1'b0;
        kp_sh = 3'd5; ki_sh = 4'd12;
        step_clk(8'sd64);
        check_u(12'sd2, "TEST5_config_narrow");

        // MEDIUM: kp_sh=3 (2^-3), ki_sh=9 (2^-9), v=64 -> P=8, I=64/512 -> u=8
        rst = 1'b1; step_clk(8'sd0); rst = 1'b0;
        kp_sh = 3'd3; ki_sh = 4'd9;
        step_clk(8'sd64);
        check_u(12'sd8, "TEST5_config_medium");

        // WIDE: kp_sh=2 (2^-2), ki_sh=7 (2^-7), v=64 -> P=16, I=64/128 -> u=17 (16.5 rounds to 17)
        rst = 1'b1; step_clk(8'sd0); rst = 1'b0;
        kp_sh = 3'd2; ki_sh = 4'd7;
        step_clk(8'sd64);
        check_u(12'sd17, "TEST5_config_wide");

        // -----------------------------------------------------------------
        // TEST 6: SATURATION & NO WRAPAROUND
        // -----------------------------------------------------------------
        rst = 1'b1; step_clk(8'sd0); rst = 1'b0;
        kp_sh = 3'd2; ki_sh = 4'd7;
        for (cyc = 0; cyc < 2500; cyc = cyc + 1) begin
            step_clk(8'sd127);
        end
        check_u(12'sd2047, "TEST6_pos_saturation_2047");

        // One more max positive step must stay +2047 (no wraparound)
        step_clk(8'sd127);
        check_u(12'sd2047, "TEST6_pos_no_wraparound");

        for (cyc = 0; cyc < 5000; cyc = cyc + 1) begin
            step_clk(-8'sd128);
        end
        check_u(-12'sd2048, "TEST6_neg_saturation_m2048");

        // One more max negative step must stay -2048 (no wraparound)
        step_clk(-8'sd128);
        check_u(-12'sd2048, "TEST6_neg_no_wraparound");

        // -----------------------------------------------------------------
        // TEST 7: EDGE CASES (mid-operation reset, max/min inputs, en toggle)
        // -----------------------------------------------------------------
        rst = 1'b1; step_clk(8'sd127);
        check_u(12'sd0, "TEST7_mid_op_reset");
        rst = 1'b0;

        // Max positive 8-bit input (+127) with WIDE: P=31.75, I=0.992 -> 32.74 -> rounds to 33
        step_clk(8'sd127);
        check_u(12'sd33, "TEST7_max_pos_input_127");

        // Disable, then re-enable with max negative 8-bit input (-128)
        en = 1'b0;
        step_clk(-8'sd128);
        check_u(12'sd33, "TEST7_en_toggle_hold");
        en = 1'b1;
        // Now P=-32, I=0.992-1.0=-0.008 -> u=-32.008 -> rounds to -32
        step_clk(-8'sd128);
        check_u(-12'sd32, "TEST7_max_neg_input_m128");

        $display("---------------------------------------------------------");
        $display("DLF_TB SUMMARY: %0d PASSED, %0d FAILED", pass_count, fail_count);
        $display("---------------------------------------------------------");
        $finish;
    end

endmodule
