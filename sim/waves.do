# waves.do - compile, run and show the RV32I waveform
# Run from the repo root (not sim/) in Questa with:  do sim/waves.do

vlib work
vlog -sv rtl/*.sv tb/rv32i_top_tb.sv

vsim -voptargs=+acc work.rv32i_top_tb

add wave -label clk         sim:/rv32i_top_tb/dut/clk
add wave -label pc          -radix hex      sim:/rv32i_top_tb/dut/pc_current
add wave -label instr       -radix hex      sim:/rv32i_top_tb/dut/instr
add wave -label alu_result  -radix hex      sim:/rv32i_top_tb/dut/alu_result
add wave -label reg_write                   sim:/rv32i_top_tb/dut/reg_write
add wave -label rd          -radix unsigned sim:/rv32i_top_tb/dut/rd_addr
add wave -label wb_data     -radix hex      sim:/rv32i_top_tb/dut/wb_data

run -all
wave zoom range 0ns 85ns
