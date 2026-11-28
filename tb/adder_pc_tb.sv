module adder_pc_tb;

    logic [31:0] a;
    logic [31:0] sum;

    int tests  = 0;
    int errors = 0;

    // Instantiate the module under test
    adder_pc dut (
        .a(a),
        .sum(sum)
    );

    initial begin
        // Test 1: starting PC
        a = 32'd0;

        #10;

        tests++;
        if (sum !== 32'd4) begin
            errors++;
            $error("Test 1 failed: expected 4, got %0d", sum);
        end

        // Test 2: normal increment
        a = 32'd4;

        #10;

        tests++;
        if (sum !== 32'd8) begin
            errors++;
            $error("Test 2 failed: expected 8, got %0d", sum);
        end

        // Test 3: overflow wraparound
        a = 32'hFFFFFFFC;

        #10;

        tests++;
        if (sum !== 32'h00000000) begin
            errors++;
            $error("Test 3 failed: expected 0, got %0h", sum);
        end

        $display("----------------------------------------");
        if (errors == 0)
            $display("ADDER_PC: ALL %0d TESTS PASSED", tests);
        else
            $display("ADDER_PC: %0d OF %0d TESTS FAILED", errors, tests);
        $display("----------------------------------------");

        $finish;
    end

endmodule
