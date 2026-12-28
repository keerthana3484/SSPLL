`timescale 1ns / 1ps

// File-driven Verilog testbench for Stage 7 Python-vs-Verilog equivalence.
// Reads (rst, en, kp_sh, ki_sh, v) per cycle from equiv_stimulus.txt
// and writes (cycle, u) to verilog_outputs.txt.
module dlf_equiv_tb;

    reg               clk;
    reg               rst;
    reg               en;
    reg  signed [7:0] v;
    reg         [2:0] kp_sh;
    reg         [3:0] ki_sh;
    wire signed [11:0] u;

    integer stim_fd;
    integer out_fd;
    integer scan_rc;
    integer cyc;
    integer in_rst;
    integer in_en;
    integer in_kp;
    integer in_ki;
    integer in_v;

    dlf dut (
        .clk   (clk),
        .rst   (rst),
        .en    (en),
        .v     (v),
        .kp_sh (kp_sh),
        .ki_sh (ki_sh),
        .u     (u)
    );

    initial clk = 1'b0;
    always #5 clk = ~clk;

    initial begin
        $dumpfile("results/waveforms/dlf_equiv_tb.vcd");
        $dumpvars(0, dlf_equiv_tb);

        stim_fd = $fopen("results/equiv_stimulus.txt", "r");
        if (stim_fd == 0) begin
            $display("ERROR: Could not open results/equiv_stimulus.txt");
            $fatal(1);
        end

        out_fd = $fopen("results/verilog_outputs.txt", "w");
        if (out_fd == 0) begin
            $display("ERROR: Could not open results/verilog_outputs.txt");
            $fatal(1);
        end

        cyc = 0;
        while (!$feof(stim_fd)) begin
            scan_rc = $fscanf(stim_fd, "%d %d %d %d %d\n", in_rst, in_en, in_kp, in_ki, in_v);
            if (scan_rc == 5) begin
                rst   = in_rst[0];
                en    = in_en[0];
                kp_sh = in_kp[2:0];
                ki_sh = in_ki[3:0];
                v     = in_v[7:0];
                @(posedge clk);
                #1;
                $fwrite(out_fd, "%0d %0d\n", cyc, u);
                cyc = cyc + 1;
            end
        end

        $fclose(stim_fd);
        $fclose(out_fd);
        $display("dlf_equiv_tb completed %0d cycles.", cyc);
        $finish;
    end

endmodule
