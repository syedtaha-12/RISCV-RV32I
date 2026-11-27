# run_mutants.py
#
# Mutation testing for the testbenches: checks that they actually FAIL when
# the RTL is wrong, not just that they pass when it's right.
#
# For each mutant below, this copies rtl/, tb/ and rv32i_top_program.hex into
# a fresh scratch folder, plants one deliberate bug (a single text
# substitution in one RTL file), compiles everything with vlog, and runs
#   - tb/rv32i_top_tb.sv (the integration test), and
#   - the unit testbench for the mutated module (see UNIT_TB).
# A mutant is "killed" if a testbench fails, and "survives" if all pass. A
# survivor is a bug class the tests can't see.
#
# An unmutated BASELINE copy runs first and must pass; otherwise the script
# stops. The real rtl/ and tb/ are never modified.
#
# Requirements: Questa (vlib/vlog/vsim) on PATH, Python 3. Runs sequentially
# because the node-locked Questa license allows only one session at a time,
# so close any open Questa GUI first.
#
# Run from anywhere:
#   python sim/run_mutants.py            # repo = parent of this script's folder
#   python sim/run_mutants.py <repo>     # or point it at a repo explicitly

import os, re, shutil, subprocess, sys, tempfile

REPO = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(tempfile.gettempdir(), "rv32i_mutants")

UNIT_TB = {
    "alu.sv": "alu_tb", "branch_comparator.sv": "branch_comparator_tb",
    "load_extend.sv": "load_extend_tb", "data_mem.sv": "data_mem_tb",
    "next_pc_mux.sv": "next_pc_mux_tb", "imm_gen.sv": "imm_gen_tb",
    "control.sv": "control_tb", "next_pc_select_logic.sv": "next_pc_select_logic_tb",
}

# (id, file, original text, mutated text, description)
MUTANTS = [
    ("ALU-1", "alu.sv", "alu_out = a - b;", "alu_out = a + b;", "SUB computes ADD"),
    ("ALU-2", "alu.sv", "alu_out = a ^ b;", "alu_out = a | b;", "XOR computes OR"),
    ("ALU-3", "alu.sv", "alu_out = $signed(a) >>> b[4:0];", "alu_out = a >> b[4:0];", "SRA is logical (no sign fill)"),
    ("ALU-4", "alu.sv", "alu_out = a >> b[4:0];", "alu_out = $signed(a) >>> b[4:0];", "SRL is arithmetic (sign fill)"),
    ("ALU-5", "alu.sv", "$signed(a) < $signed(b)", "a < b", "SLT compares unsigned"),
    ("ALU-6", "alu.sv", "                    a < b", "                    $signed(a) < $signed(b)", "SLTU compares signed"),
    ("ALU-7", "alu.sv", "alu_out = a << b[4:0];", "alu_out = a << b;", "SLL doesn't mask shift amount to 5 bits"),
    ("BR-1", "branch_comparator.sv", "(rs1_data == rs2_data)", "(rs1_data >= rs2_data)", "BEQ uses >="),
    ("BR-2", "branch_comparator.sv", "(rs1_data != rs2_data)", "(rs1_data > rs2_data)", "BNE uses >"),
    ("BR-3", "branch_comparator.sv", "($signed(rs1_data) < $signed(rs2_data))", "(rs1_data < rs2_data)", "BLT compares unsigned"),
    ("BR-4", "branch_comparator.sv", "($signed(rs1_data) >= $signed(rs2_data))", "(rs1_data >= rs2_data)", "BGE compares unsigned"),
    ("BR-5", "branch_comparator.sv", "3'b110: branch_taken = (rs1_data < rs2_data)", "3'b110: branch_taken = ($signed(rs1_data) < $signed(rs2_data))", "BLTU compares signed"),
    ("BR-6", "branch_comparator.sv", "3'b111: branch_taken = (rs1_data >= rs2_data)", "3'b111: branch_taken = ($signed(rs1_data) >= $signed(rs2_data))", "BGEU compares signed"),
    ("LD-1", "load_extend.sv", "{{24{mem_data[7]}}, mem_data[7:0]}", "{24'b0, mem_data[7:0]}", "LB zero-extends"),
    ("LD-2", "load_extend.sv", "{{16{mem_data[15]}}, mem_data[15:0]}", "{16'b0, mem_data[15:0]}", "LH zero-extends"),
    ("ST-1", "data_mem.sv", "mem[addr] <= write_data[7:0];", "mem[addr] <= write_data[7:0]; mem[addr + 1] <= write_data[15:8];", "SB writes 2 bytes"),
    ("ST-2", "data_mem.sv", "mem[addr + 1] <= write_data[15:8];", "mem[addr + 1] <= write_data[15:8]; mem[addr + 2] <= write_data[23:16]; mem[addr + 3] <= write_data[31:24];", "SH writes 4 bytes"),
    ("IMM-1", "imm_gen.sv", "{{20{instr[31]}}, instr[31:20]}", "{20'b0, instr[31:20]}", "I-type imm not sign-extended"),
    ("IMM-2", "imm_gen.sv", "{{20{instr[31]}}, instr[31:25], instr[11:7]}", "{20'b0, instr[31:25], instr[11:7]}", "S-type imm not sign-extended"),
    ("IMM-3", "imm_gen.sv", "{{19{instr[31]}}, instr[31], instr[7],", "{19'b0, instr[31], instr[7],", "B-type imm not sign-extended"),
    ("IMM-4", "imm_gen.sv", "{{11{instr[31]}}, instr[31], instr[19:12],", "{11'b0, instr[31], instr[19:12],", "J-type imm not sign-extended"),
    ("PC-1", "next_pc_mux.sv", "{jalr_inst_address[31:1], 1'b0}", "jalr_inst_address", "JALR doesn't clear bit 0"),
    ("PC-2", "next_pc_select_logic.sv", "jal_inst_bool || (branch_inst_bool && branch_taken)", "(branch_inst_bool && branch_taken)", "JAL never jumps"),
    ("CTL-1", "control.sv", "alu_a_sel = 2'b01; // ALU input A = PC", "alu_a_sel = 2'b00; // ALU input A = PC", "AUIPC adds to rs1 instead of PC"),
]

PASS_RE = re.compile(r"ALL \d+ CHECKS PASSED")

def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, shell=True, timeout=180).stdout

def run_case(mid, mfile, old, new):
    d = os.path.join(WORK, mid)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(REPO, "rtl"), os.path.join(d, "rtl"))
    shutil.copytree(os.path.join(REPO, "tb"), os.path.join(d, "tb"))
    shutil.copy(os.path.join(REPO, "rv32i_top_program.hex"), d)
    if mfile:
        p = os.path.join(d, "rtl", mfile)
        src = open(p, newline="").read()
        n = src.count(old)
        if n < 1:
            return ("BAD-MUTANT", "-", f"text not found in {mfile}")
        open(p, "w", newline="").write(src.replace(old, new, 1))
    run("vlib work", d)
    c = run("vlog -quiet -sv rtl/*.sv tb/*.sv", d)
    if "Error" in c:
        return ("COMPILE-ERR", "-", c[-400:])
    top = run('vsim -c -quiet rv32i_top_tb -do "run -all; quit -f"', d)
    if "License" in top:
        return ("LICENSE", "-", "")
    top_res = "pass" if PASS_RE.search(top) else "FAIL"
    unit_res = "-"
    if mfile in UNIT_TB:
        u = run(f'vsim -c -quiet {UNIT_TB[mfile]} -do "run -all; quit -f"', d)
        unit_res = "FAIL" if re.search(r"\bFAIL|\*\* Error|# Errors: [1-9]", u) else "pass"
    first_fail = next((l.strip("# ").strip() for l in top.splitlines() if "FAIL" in l), "")
    return (top_res, unit_res, first_fail)

base = run_case("BASELINE", None, None, None)
print(f"BASELINE (no mutation): top={base[0]} {base[2]}")
if base[0] != "pass":
    sys.exit("baseline does not pass; aborting")

rows = []
for mid, mfile, old, new, desc in MUTANTS:
    top, unit, info = run_case(mid, mfile, old, new)
    rows.append((mid, desc, top, unit, info))
    print(f"{mid:6s} | {desc:42s} | top={top:5s} | unit={unit:5s} | {info[:90]}", flush=True)

killed = sum(1 for r in rows if r[2] == "FAIL")
print(f"\nrv32i_top_tb killed {killed}/{len(rows)}")
print("survived top-level:", ", ".join(r[0] for r in rows if r[2] == "pass"))
print("survived BOTH top and unit tb:", ", ".join(r[0] for r in rows if r[2] == "pass" and r[3] != "FAIL"))
