`timescale 1ns/1ps

module alu_tb;

    logic [31:0] a;
    logic [31:0] b;
    logic [3:0]  alu_op;
    logic [31:0] alu_out;

    int tests  = 0;
    int errors = 0;

    localparam logic [3:0] ALU_ADD  = 4'b0000;
    localparam logic [3:0] ALU_SUB  = 4'b0001;
    localparam logic [3:0] ALU_AND  = 4'b0010;
    localparam logic [3:0] ALU_OR   = 4'b0011;
    localparam logic [3:0] ALU_XOR  = 4'b0100;
    localparam logic [3:0] ALU_SLL  = 4'b0101;
    localparam logic [3:0] ALU_SRL  = 4'b0110;
    localparam logic [3:0] ALU_SRA  = 4'b0111;
    localparam logic [3:0] ALU_SLT  = 4'b1000;
    localparam logic [3:0] ALU_SLTU = 4'b1001;

    alu dut (
        .a       (a),
        .b       (b),
        .alu_op  (alu_op),
        .alu_out (alu_out)
    );

    initial begin

        // ADD: 12 + 4 = 16
        a      = 32'd12;
        b      = 32'd4;
        alu_op = ALU_ADD;

        #2;

        tests++;
        if (alu_out !== 32'd16) begin
            errors++;
            $error("ADD failed: expected 16, got %0d", alu_out);
        end

        // SUB: 50 - 20 = 30
        a      = 32'd50;
        b      = 32'd20;
        alu_op = ALU_SUB;

        #2;

        tests++;
        if (alu_out !== 32'd30) begin
            errors++;
            $error("SUB failed: expected 30, got %0d", alu_out);
        end

        // AND: 50 & 20 = 16
        a      = 32'd50;
        b      = 32'd20;
        alu_op = ALU_AND;

        #2;

        tests++;
        if (alu_out !== 32'd16) begin
            errors++;
            $error("AND failed: expected 16, got %0d", alu_out);
        end

        // OR: 6 | 0 = 6
        a      = 32'd6;
        b      = 32'd0;
        alu_op = ALU_OR;

        #2;

        tests++;
        if (alu_out !== 32'd6) begin
            errors++;
            $error("OR failed: expected 6, got %0d", alu_out);
        end

        // SLL: 24 << 2 = 96
        a      = 32'd24;
        b      = 32'd2;
        alu_op = ALU_SLL;

        #2;

        tests++;
        if (alu_out !== 32'd96) begin
            errors++;
            $error("SLL failed: expected 96, got %0d", alu_out);
        end

        // SRL: 24 >> 2 = 6
        a      = 32'd24;
        b      = 32'd2;
        alu_op = ALU_SRL;

        #2;

        tests++;
        if (alu_out !== 32'd6) begin
            errors++;
            $error("SRL failed: expected 6, got %0d", alu_out);
        end

        // SRA: -16 >>> 2 = -4
        a      = -32'sd16;
        b      = 32'd2;
        alu_op = ALU_SRA;

        #2;

        tests++;
        if (alu_out !== -32'sd4) begin
            errors++;
            $error(
                "SRA failed: expected -4, got %0d",
                $signed(alu_out)
            );
        end

        // SLT signed: -5 < 2 is true
        a      = -32'sd5;
        b      = 32'd2;
        alu_op = ALU_SLT;

        #2;

        tests++;
        if (alu_out !== 32'd1) begin
            errors++;
            $error("SLT failed: expected 1, got %0d", alu_out);
        end

        // SLTU unsigned:
        // 0xFFFFFFFF = 4,294,967,295 unsigned
        // 4,294,967,295 < 2 is false
        a      = 32'hFFFFFFFF;
        b      = 32'd2;
        alu_op = ALU_SLTU;

        #2;

        tests++;
        if (alu_out !== 32'd0) begin
            errors++;
            $error("SLTU failed: expected 0, got %0d", alu_out);
        end

        // XOR: bits set in both inputs must clear, so XOR and OR differ
        // 0xF0F0F0F0 ^ 0xFF00FF00 = 0x0FF00FF0 (OR would give 0xFFF0FFF0)
        a      = 32'hF0F0F0F0;
        b      = 32'hFF00FF00;
        alu_op = ALU_XOR;

        #2;

        tests++;
        if (alu_out !== 32'h0FF00FF0) begin
            errors++;
            $error("XOR failed: expected 0FF00FF0, got %h", alu_out);
        end

        // SRL on a negative value must fill with zeros, not the sign bit
        // 0xFFFFFFF0 >> 4 = 0x0FFFFFFF (SRA would give 0xFFFFFFFF)
        a      = 32'hFFFFFFF0;
        b      = 32'd4;
        alu_op = ALU_SRL;

        #2;

        tests++;
        if (alu_out !== 32'h0FFFFFFF) begin
            errors++;
            $error("SRL (negative input) failed: expected 0FFFFFFF, got %h", alu_out);
        end

        // SLL uses only the low 5 bits of the shift amount
        // 1 << 33 -> shift by 33 & 31 = 1 -> 2 (an unmasked shift would give 0)
        a      = 32'd1;
        b      = 32'd33;
        alu_op = ALU_SLL;

        #2;

        tests++;
        if (alu_out !== 32'd2) begin
            errors++;
            $error("SLL (shift amount >= 32) failed: expected 2, got %0d", alu_out);
        end

        $display("----------------------------------------");
        if (errors == 0)
            $display("ALU: ALL %0d TESTS PASSED", tests);
        else
            $display("ALU: %0d OF %0d TESTS FAILED", errors, tests);
        $display("----------------------------------------");
        $stop;

    end

endmodule