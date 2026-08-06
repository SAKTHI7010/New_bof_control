"""
Help / documentation panel.

Reproduces the reference HTML console's full documentation: ten sections with
the equation blocks, spreadsheet cell-map tables and callouts, rendered in a
scrollable pane with the exact desktop palette.  Content is faithful to
BOF_Integrated_Control_Model_v2.html.
"""
from __future__ import annotations

import tkinter as tk

from .theme import C


# ----------------------------------------------------------------------
# Documentation content.  Each item is (kind, payload):
#   h2       -> section heading            payload = str
#   h3       -> sub-heading                payload = str
#   p        -> paragraph                  payload = str
#   eq       -> monospace formula block    payload = str (multi-line, aligned)
#   table    -> grid                       payload = [header_row, *data_rows]
#   note     -> neutral callout            payload = str
#   warn     -> amber callout              payload = str
#   hint     -> faint disclaimer line      payload = str
# ----------------------------------------------------------------------
DOC = [
    ("h2", "1 \u00b7 What this tool does"),
    ("p", "This application carries both halves of BOF process control: a static "
          "model that calculates the charge before the heat (how much oxygen, lime "
          "and dolomite to use, and where the heat will turn down), and a dynamic "
          "model that follows the blow during the heat from the waste-gas analysis "
          "and warns of a dry blow. The static model sets the blow target; the "
          "dynamic model tracks against it."),
    ("p", "This is a dynamic control model for a top-blown Basic Oxygen Furnace "
          "(BOF / LD converter). During the ~15-minute oxygen blow it reads the "
          "continuously-measured waste-gas analysis (CO, CO\u2082, O\u2082, H\u2082), "
          "waste-gas flow, lance oxygen flow and lance height, and reconstructs "
          "\u2014 second by second \u2014 what is happening inside the vessel that "
          "instruments cannot see directly: the post-combustion ratio, the slag "
          "composition and weight (FeO, CaO, SiO\u2082, basicity), and the carbon "
          "and silicon in the bath. From these it raises an early warning of a "
          "dry blow / slopping condition and advises when to raise the lance."),
    ("p", "Everything runs locally \u2014 no server, no licence, no internet. It is "
          "intended to sit on a control-room screen next to the blowing desk, "
          "replaying recorded heats for training and analysis, or driven by a live "
          "data feed exported as CSV."),
    ("note", "The computation reproduces the supplied program-sequence workbook "
             "(heat B289502) to within rounding at every step: final carbon "
             "0.068\u2009%, final slag 13.7\u2009t, final basicity 3.9. Editing any "
             "parameter recomputes the whole heat from the measured log."),

    ("h2", "2 \u00b7 The static model \u2014 charge calculation"),
    ("p", "Before oxygen is turned on, the static model answers the charge "
          "questions: given this ladle of hot metal and this scrap, how much oxygen "
          "will the heat need, how much lime and dolomite must go in, how much steel "
          "and slag will come out, and at what temperature will it turn down?"),
    ("p", "It is a simultaneous mass and enthalpy balance, not a correlation. Five "
          "element balances are solved at once:"),
    ("eq", "           steel      slag        gas      dolomite     lime\n"
           "Fe    Fe_st/100   FeO*56/7200      0          0            0\n"
           "Si    Si_st/100   SiO2*28/6000     0     -SiO2d*28/6000  -SiO2l*28/6000\n"
           "C     C_st/100        0         12/22.4       0            0\n"
           "Mg        0       MgO/100          0      -MgOd/100     -MgOl/100\n"
           "Ca        0       CaO/100          0      -CaOd/100     -CaOl/100"),
    ("p", "The right-hand side is what each element brings in \u2014 from hot metal, "
          "scrap, ore, DRI, mill scale and raw dolomite. Solving the 5\u00d75 system "
          "gives, in one step, the steel weight, slag weight, off-gas volume, "
          "calcined-dolomite requirement and lime requirement. Lime and dolomite are "
          "then divided by their yield factors (loss on ignition and a 95\u2009% "
          "utilisation)."),
    ("h3", "Target slag from basicity"),
    ("p", "The operator sets the target basicity V, FeO and MgO; the CaO and "
          "SiO\u2082 that the slag must contain follow directly (the 5\u2009% allows "
          "for MnO, P\u2082O\u2085 and minors):"),
    ("eq", "CaO_slag  = (100 - FeO - MgO - 5) * V / (1 + V)\n"
           "SiO2_slag = (100 - FeO - MgO - 5) * 1 / (1 + V)"),
    ("h3", "Oxygen requirement"),
    ("p", "Oxygen is summed over everything it ends up in \u2014 the slag oxides, the "
          "CO/CO\u2082 leaving as gas \u2014 less the oxygen already supplied by ore, "
          "mill scale and raw dolomite:"),
    ("eq", "O2_mass  = slag oxides (SiO2, FeO, P2O5, MnO)\n"
           "         + off-gas (CO + CO2)\n"
           "         - oxygen credited from ore / mill scale / raw dolomite\n"
           "O2_vol   = 22.4 * O2_mass / 32  +  C_loss  +  100\n"
           "C_loss   = err_oxy + 322 - 1589 * Si_hm"),
    ("h3", "Turndown temperature"),
    ("p", "The final steel temperature is the root of a complete enthalpy balance "
          "\u2014 sensible heat of steel, slag and off-gas, minus the oxidation "
          "exotherms of C, Si, Mn, P and Fe, minus the ore-reduction and "
          "dolomite-calcination endotherms, minus the heat brought in by the hot "
          "metal, minus the balance closure term:"),
    ("eq", "enthalpy_out(T) - exotherms + endotherms - HM_enthalpy - Heatloss = 0\n"
           "Heatloss = err_heat*1e6 - 841228.63 - 40804932.056*Si_hm - 2213.36*ConvLife"),
    ("p", "The relation is linear in T, so it is solved exactly."),
    ("h3", "Steel chemistry at turndown"),
    ("p", "Manganese, phosphorus and sulphur are predicted from their equilibrium "
          "partition between steel and slag at the turndown temperature:"),
    ("eq", "Mn = Mn_in *100 / ( slag*(55/71)*exp(26500/T_K - 0.75*ln(C) - 12.198) + steel )\n"
           "P  = P_in  *100 / ( slag*(62/142)*exp(24377/T_K - 0.0711*MgO - 7.71814) + steel )\n"
           "S  = S_in  *100 / ( slag*(2.7*V + 5) + steel )"),
    ("warn", "The two correction terms.  err_heat (GJ) and err_oxy (NM\u00b3) are the "
             "heat- and oxygen-balance closure residuals supplied by the plant's "
             "ANN/GA layer in the original MATLAB program. They are small "
             "corrections riding on the regression baseline, not free knobs \u2014 "
             "leave them at their fitted values unless you are re-tuning the model "
             "against measured heats."),
    ("h3", "Handing the blow target across"),
    ("p", "The oxygen requirement is the blow setpoint. Press Set blow target and it "
          "is drawn on every dynamic chart and shown beside the live oxygen counter, "
          "so the blow can be tracked against the number the static model asked for."),
    ("note", "For the reference heat B289502 the static model reproduces the charge "
             "that was actually made: lime 6.92\u2009t (actual 6.923), calcined "
             "dolomite 2.57\u2009t (actual 2.575), oxygen 5941\u2009NM\u00b3, steel "
             "140.2\u2009t. The basicity that requirement implies, 3.94, is within "
             "0.01 of the 3.93 the dynamic model computes independently from the "
             "waste gas \u2014 two different balances, same answer."),

    ("h2", "3 \u00b7 The dynamic model \u2014 how it works"),
    ("p", "Oxygen blown onto the bath removes carbon as CO. Some of that CO burns "
          "further to CO\u2082 above the bath \u2014 this is post-combustion, and it "
          "releases extra heat. The fraction that has burned to CO\u2082 is the "
          "post-combustion ratio (PCR). The measured waste-gas composition therefore "
          "carries a live signature of both the decarburization rate and the state "
          "of the slag."),
    ("p", "The model runs three linked balances each second:"),
    ("p", "\u2022  Gas / carbon balance \u2014 corrects the measured CO and CO\u2082 "
          "for air infiltration at the mouth, then derives the actual PCR and the "
          "instantaneous decarburization rate dC/dt, which integrates down to %C in "
          "the bath."),
    ("p", "\u2022  Oxygen-to-slag balance \u2014 the oxygen supplied that does not "
          "leave as CO/CO\u2082 and is not consumed oxidising silicon must be going "
          "into the slag as FeO. The net rate is dO_slag/dt; it builds the FeO "
          "inventory."),
    ("p", "\u2022  Slag balance \u2014 SiO\u2082 from silicon oxidation, CaO from "
          "lime dissolution (kinetics driven by the current FeO level), and FeO "
          "together give slag weight, the three oxide percentages and the basicity "
          "V = CaO / SiO\u2082."),

    ("h2", "4 \u00b7 Post-combustion, measured vs theoretical"),
    ("p", "The actual PCR comes from the air-corrected mouth gas:"),
    ("eq", "PCR_actual = %CO\u2082 / (%CO + %CO\u2082) \u00d7 100"),
    ("p", "A theoretical PCR is computed from the jet geometry using the "
          "dimensionless lance-height group h/d\u2080 (impingement depth relative to "
          "nozzle diameter), following the Hirai post-combustion correlation:"),
    ("eq", "h/d\u2080 = L_g/d\u2080 \u2212 H_c/d\u2080\n"
           "PCR_theo = ( 0.1\u00b7(h/d\u2080)^0.3 \u2212 (h/d\u2080)^\u22120.7 "
           "+ 0.01 ) \u00d7 100"),
    ("p", "The ratio of the two is the Relative PCR, \u03b1m/\u03b1c \u2014 how the "
          "real post-combustion compares to what the current lance height should "
          "deliver. A falling Relative PCR while the lance is unchanged is one of the "
          "clearest early markers of a slag going dry."),
    ("eq", "Relative PCR = PCR_actual / PCR_theo"),
    ("p", "The displayed Relative PCR is smoothed with a 4-point running median to "
          "reject single-sample gas-analyser spikes."),

    ("h2", "5 \u00b7 Dry-blow / slopping early warning"),
    ("p", "A dry blow occurs when the slag loses its FeO and stops foaming. The "
          "metal is still decarburizing hard, but the collapsed slag can no longer "
          "absorb the energy of the rising gas \u2014 the heat spits, ejects metal "
          "and slopping can follow. The reverse problem, an over-foamed slag, causes "
          "slopping over the mouth. Both are preceded by the same measurable drift "
          "in the waste-gas signals."),
    ("p", "The detector combines five signals into a single 0\u2013100 risk score. "
          "Each signal is scored 0\u20131 across an operator-set band and then "
          "weighted:"),
    ("table", [
        ["Signal", "Why it matters", "Default band", "Weight"],
        ["Rel-PCR fall", "foam thinning, poorer post-combustion", "0.50 \u2192 0.15", "0.20"],
        ["Low FeO", "slag being stripped of iron oxide", "20 % \u2192 8 %", "0.25"],
        ["\u2212dO_slag/dt", "slag losing oxygen (FeO consumed)", "floor \u22121.5 kg/s", "0.25"],
        ["High dC/dt", "very fast decarburization", "7 \u2192 10 kg/s", "0.20"],
        ["Gas-flow rise", "surging waste-gas at the mouth", "1000 \u2192 1300 NM\u00b3/min", "0.10"],
    ]),
    ("p", "The score is gated during the early silicon-blow (to suppress start-up "
          "noise), smoothed, and must stay above a level for several seconds before "
          "the state latches. Two thresholds set the state:"),
    ("p", "\u2022  Watch (default 45) \u2014 amber. Foam is thinning; stage the "
          "correction."),
    ("p", "\u2022  Risk (default 62) \u2014 red. Dry / slopping imminent; raise the "
          "lance now."),
    ("warn", "For the reference heat, the Watch advisory fires at about 2100\u2009NM\u00b3 "
             "of oxygen and full Risk at about 2870\u2009NM\u00b3, bracketing the "
             "published recommendation to raise the lance at ~2500\u2009NM\u00b3. "
             "Acting at the advisory point pre-empts the collapse."),
    ("p", "Corrective action.  Raising the lance increases the impingement height, "
          "softens the jet, and promotes FeO generation in the slag \u2014 "
          "re-foaming it. That is why the tool's primary advice is to lift the lance; "
          "if spitting continues, oxygen flow is trimmed as well."),

    ("h2", "6 \u00b7 Equations and spreadsheet cell map"),
    ("p", "Every quantity below carries the column letter it occupies in the source "
          "workbook, so results can be traced back cell-for-cell. Measured inputs are "
          "read from the heat log; the rest are computed."),
    ("h3", "Measured inputs (per second)"),
    ("table", [
        ["Cell", "Quantity"],
        ["A", "process moment, s"],
        ["M / N / O / P", "waste gas %O\u2082 / %H\u2082 / %CO / %CO\u2082"],
        ["Q", "waste-gas flow, NM\u00b3/h"],
        ["R", "lance oxygen flow, NM\u00b3/h"],
        ["T", "lance height, cm"],
    ]),
    ("h3", "Gas correction & post-combustion"),
    ("eq", "AA  N\u2082%      = 100 \u2212 %O\u2082 \u2212 %CO\u2082 \u2212 %O\u2082(gas) \u2212 %H\u2082\n"
           "AB  N\u2082 flow  = Q \u00b7 N\u2082% / 100\n"
           "AC  %CO*     = ( O\u00b7(Q\u2212n) + (2\u00b721/79)\u00b7100\u00b7(AB\u2212e) ) \u00b7 100 / ((O+P)\u00b7(Q\u2212n))   [\u2264 100]\n"
           "AD  %CO\u2082*    = ( P\u00b7(Q\u2212n) \u2212 (2\u00b721/79)\u00b7100\u00b7(AB\u2212e) ) \u00b7 100 / ((O+P)\u00b7(Q\u2212n))   [\u2265 0]\n"
           "AE  PCR      = AD\u00b7100 / (AC+AD)\n"
           "AF  p\u2080       = R\u00b7\u221a298 / (1.44e5 \u00b7 6 \u00b7 d\u2080\u00b2)\n"
           "AG  Hc/d\u2080    = 4.12\u00b7p\u2080 \u2212 1.86\n"
           "AH  Lg/d\u2080    = T / (100\u00b7d\u2080)\n"
           "AI  h/d\u2080     = AH \u2212 AG\n"
           "AJ  PCR_theo = (0.1\u00b7(AI)^0.3 \u2212 (AI)^\u22120.7 + 0.01)\u00b7100\n"
           "AK  Rel-PCR  = AE / AJ         AL = median-4(AK)"),
    ("h3", "Oxygen-to-slag & slag build-up"),
    ("eq", "BA  mouth flow = (O+P)\u00b7(Q\u2212n)/100\n"
           "BB  O\u2082 in WG  = ( (BA\u00b7CO/100)/2 + BA\u00b7CO\u2082/100 ) / 3600\n"
           "BD  %Si       = A\u2080\u00b7exp(\u2212k\u00b7t)\n"
           "BF  O\u2082 w/ Si  = ((%Si[t-1]\u2212%Si[t])\u00b7Wsteel\u00b71000/100)\u00b722.4/28\n"
           "BG  dOslag/dt = (R[t-1]/60)\u00b7f \u2212 BB \u2212 BF          (f = flow error factor)\n"
           "BH  \u0394FeO      = BG\u00b772/11.2            BI = \u03a3 FeO   (init 500 kg)\n"
           "BJ  \u0394SiO\u2082     = BF\u00b760/22.4            BK = \u03a3 SiO\u2082  (init 360 kg)\n"
           "BL  CaO diss  = (kLime\u00b7%FeO[t-1])\u00b7(100\u2212%FeO[t-1])   BM = \u03a3 CaO (init 1140 kg)\n"
           "BN  slag wt   = CaO + SiO\u2082 + FeO      (init 2000 kg)\n"
           "BO/BP/BQ      = %CaO / %SiO\u2082 / %FeO\n"
           "BR  basicity  = %CaO / %SiO\u2082"),
    ("h3", "Bath carbon & silicon"),
    ("eq", "BU  dC/dt = 0.86 \u00b7 BA \u00b7 (CO+CO\u2082) \u00b7 12 / (22.4\u00b73600\u00b7100)   kg/s\n"
           "BV  %C    = %C[t-1] \u2212 (dC/dt \u00b7 100)/(Wsteel\u00b71000)        (init 4.40 %)\n"
           "BD  %Si   already above                                   (init 0.51 %)"),
    ("h3", "Constants (workbook block BX / initials)"),
    ("table", [
        ["Cell", "Meaning", "Default"],
        ["BX6", "steel weight, t", "140.2"],
        ["BX5", "lime-dissolution factor", "0.005"],
        ["BX4", "flow error factor", "1.33"],
        ["BX2 / BX3", "N\u2082 correction / N\u2082 error", "0 / 0"],
        ["d\u2080", "lance throat diameter, m", "0.0266"],
        ["\u2014", "nozzles / O\u2082 temp", "6 / 298 K"],
    ]),

    ("h2", "7 \u00b7 Using the interface"),
    ("h3", "Charge tab (static model)"),
    ("p", "The charge calculator. Enter the hot-metal analysis and weight, the scrap "
          "and any ore / DRI / mill scale / raw dolomite, then the targets (steel "
          "carbon and temperature, slag basicity, FeO and MgO). Calculate charge "
          "solves the balance and returns the oxygen, lime, dolomite, steel, slag "
          "and turndown temperature, with the predicted turndown C, Mn, P and S and "
          "a charge-balance bar showing input mass against output mass and the "
          "closure error. Reference heat restores the B289502 charge. Each read-out "
          "is annotated with the actual value for that heat so you can see the model "
          "against reality."),
    ("h3", "Transport (top header)"),
    ("p", "Replay a heat like a recorder. Space play/pause, \u2192 / \u2190 step one "
          "second, Home reset. The speed selector runs from 20\u00d7 real time up to "
          "maximum. The clock shows elapsed blow time and cumulative oxygen; the "
          "phase pill tracks silicon-blow \u2192 main-blow \u2192 end-blow."),
    ("h3", "Overview tab"),
    ("p", "The converter synoptic is a live cross-section. The lance rises and falls "
          "with the measured height; the oxygen jet and fire-spot glow track the "
          "reaction intensity; the slag layer foams (bubbly orange) when healthy and "
          "collapses to a dull crust when the model detects a dry condition. The "
          "plume above the mouth thickens with waste-gas flow and the post-combustion "
          "glow brightens with PCR. Beside it, nine tabular read-outs and the "
          "operator advisory summarise the moment; the live trend strip plots the key "
          "normalized signals with a moving cursor."),
    ("h3", "Charts tab"),
    ("p", "Six engineering charts reproduce the process history: PCR / Rel-PCR / gas "
          "/ lance, dO_slag/dt & dC/dt with FeO, slag composition & weight, "
          "basicity, bath carbon & silicon, and the raw measured gas. The predicted "
          "dry-blow window is shaded and the advised lance-raise moment marked. The "
          "cursor follows playback."),
    ("h3", "Dry-Blow tab"),
    ("p", "A gauge shows the current risk score against the watch/risk bands, five "
          "chips break out each contributing signal (lit amber/red as they fire), "
          "and the trajectory chart plots the score across the whole blow with the "
          "thresholds and predicted window. The summary line states the earliest "
          "advised lance-raise oxygen moment for the heat."),
    ("h3", "Model tab"),
    ("p", "Edit balance constants, initial slag and bath values, and detector "
          "thresholds. Apply & recompute re-runs the entire heat; Restore defaults "
          "returns to the validated workbook values. Threshold pairs are entered as "
          "hi / lo (or lo / hi where noted)."),
    ("h3", "Data tab"),
    ("p", "Inspect the computed table around the cursor, load a heat CSV, or export "
          "every step (all inputs, all computed columns, risk score and state) for "
          "reporting."),

    ("h2", "8 \u00b7 Live and recorded data (CSV)"),
    ("p", "To drive the tool from your own heat, provide a comma-separated file with "
          "a header row and one row per second:"),
    ("eq", "proc,LO2flow,waste_O2,waste_H2,waste_CO,waste_CO2,waste_flow,lance_height"),
    ("p", "Column names are matched flexibly (e.g. co, waste_co both work). proc is "
          "seconds, flows in NM\u00b3/h, gas in %, lance in cm. waste_H2 is optional. "
          "Charge weights and constants are taken from the Model tab. For a live "
          "control-room feed, have the Level-2 / data-historian export the trailing "
          "buffer to this CSV on a timer and reload; the same engine then scores the "
          "running heat."),
    ("note", "The exported results CSV is a full audit trail \u2014 measured inputs "
             "alongside every derived quantity and the risk state at each second "
             "\u2014 suitable for post-heat review or feeding a plant database."),

    ("h2", "9 \u00b7 Troubleshooting"),
    ("table", [
        ["Symptom", "Likely cause / fix"],
        ["Risk never leaves green",
         "Thresholds too slack for this vessel \u2014 tighten the FeO and Rel-PCR "
         "bands or lower the Watch level on the Model tab."],
        ["Risk fires far too early",
         "Raise the early-blow gate implicitly by tightening bands, or increase the "
         "Watch/Risk levels; check the gas analyser zero."],
        ["PCR looks noisy",
         "The 4-point median already smooths Rel-PCR; persistent noise usually means "
         "air infiltration \u2014 set a small N\u2082 correction (BX2)."],
        ["Basicity unrealistic",
         "Check initial CaO/SiO\u2082 and the lime-dissolution factor (BX5) against "
         "your lime and flux practice."],
        ["CSV rejected",
         "Confirm the header names and that proc increases by one second per row; at "
         "least five valid rows are required."],
        ["Charts look empty",
         "Reload the reference heat from the Data tab, then re-apply parameters."],
    ]),

    ("h2", "10 \u00b7 Basis & references"),
    ("p", "The model structure, the waste-gas / post-combustion approach and the "
          "dry-blow diagnosis follow the static-plus-dynamic BOF control model "
          "developed and validated at JSW Steel in collaboration with IIT Madras, "
          "and the theoretical post-combustion / lance-height relationships in the "
          "classical converter-metallurgy literature (Hirai and co-workers). The "
          "numerical program sequence, constants and the reference heat B289502 are "
          "taken from the supplied workbook; this application ports that sequence "
          "faithfully and wraps it in a real-time operator interface with an added "
          "composite dry-blow detector."),
    ("hint", "This tool provides decision support from a model of the process. It "
             "complements, and does not replace, the judgement of the operator and "
             "the plant's own control system and safety procedures."),
]


class HelpPanel(tk.Frame):
    def __init__(self, master, wrap_getter=None):
        super().__init__(master, bg=C.bg)
        # wrap_getter() -> current available pixel width for paragraphs
        self._wrap_getter = wrap_getter

        head = tk.Frame(self, bg=C.bg)
        head.pack(fill="x", pady=(0, 8))
        tk.Label(head, text="Documentation", bg=C.bg, fg=C.ink,
                 font=C.h2).pack(side="left")
        tk.Label(head, text="model theory, equations, cell map and interface guide",
                 bg=C.bg, fg=C.ink_dim, font=C.sans_s).pack(side="left", padx=(10, 0))

        # scroll container -------------------------------------------------
        holder = tk.Frame(self, bg=C.panel, highlightbackground=C.line,
                          highlightthickness=1)
        holder.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(holder, bg=C.panel, highlightthickness=0, bd=0)
        vs = tk.Scrollbar(holder, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vs.set)
        vs.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.body = tk.Frame(self.canvas, bg=C.panel)
        self._win = self.canvas.create_window((0, 0), window=self.body, anchor="nw")

        self._wraps = []      # paragraph/callout labels to re-wrap on resize
        self._render()

        self.body.bind("<Configure>",
                       lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        # bind the wheel only while the pointer is over this panel
        self.canvas.bind("<Enter>", self._grab_wheel)
        self.canvas.bind("<Leave>", self._release_wheel)

    def _grab_wheel(self, _e):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind_all(seq, self._on_wheel)

    def _release_wheel(self, _e):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.unbind_all(seq)

    # -- rendering --------------------------------------------------------
    def _render(self):
        pad = 22
        for kind, payload in DOC:
            if kind == "h2":
                bar = tk.Frame(self.body, bg=C.panel)
                bar.pack(fill="x", padx=pad, pady=(22, 6))
                tk.Frame(bar, bg=C.hot, width=4, height=20).pack(side="left", padx=(0, 10))
                tk.Label(bar, text=payload, bg=C.panel, fg=C.ink, font=C.h2,
                         anchor="w").pack(side="left")
            elif kind == "h3":
                tk.Label(self.body, text=payload, bg=C.panel, fg=C.hot2, font=C.h3,
                         anchor="w").pack(fill="x", padx=pad, pady=(12, 3))
            elif kind == "p":
                lb = tk.Label(self.body, text=payload, bg=C.panel, fg=C.ink_dim,
                              font=C.sans, justify="left", anchor="w")
                lb.pack(fill="x", padx=pad, pady=(0, 6))
                self._wraps.append(lb)
            elif kind == "eq":
                box = tk.Frame(self.body, bg=C.inset, highlightbackground=C.line,
                               highlightthickness=1)
                box.pack(fill="x", padx=pad, pady=(4, 8))
                tk.Label(box, text=payload, bg=C.inset, fg=C.t_lime, font=C.mono_s,
                         justify="left", anchor="w").pack(fill="x", padx=12, pady=9)
            elif kind == "table":
                self._render_table(payload, pad)
            elif kind in ("note", "warn"):
                accent = C.hot if kind == "note" else C.warn
                fill = C.hot_soft if kind == "note" else C.warn_soft
                box = tk.Frame(self.body, bg=fill, highlightbackground=accent,
                               highlightthickness=1)
                box.pack(fill="x", padx=pad, pady=(6, 10))
                strip = tk.Frame(box, bg=fill)
                strip.pack(fill="x")
                tk.Frame(strip, bg=accent, width=4).pack(side="left", fill="y")
                lb = tk.Label(strip, text=payload, bg=fill, fg=C.ink, font=C.sans,
                              justify="left", anchor="w")
                lb.pack(side="left", fill="x", expand=True, padx=12, pady=10)
                self._wraps.append(lb)
            elif kind == "hint":
                lb = tk.Label(self.body, text=payload, bg=C.panel, fg=C.ink_faint,
                              font=C.sans_s, justify="left", anchor="w")
                lb.pack(fill="x", padx=pad, pady=(2, 18))
                self._wraps.append(lb)

    def _render_table(self, rows, pad):
        header, *data = rows
        ncol = len(header)
        grid = tk.Frame(self.body, bg=C.line, highlightbackground=C.line,
                        highlightthickness=1)
        grid.pack(fill="x", padx=pad, pady=(4, 10))
        # first column narrower for cell-map tables
        weights = [2] + [5] * (ncol - 1) if ncol > 1 else [1]
        for c, w in enumerate(weights):
            grid.grid_columnconfigure(c, weight=w, uniform="t")
        for c, txt in enumerate(header):
            cell = tk.Label(grid, text=txt, bg=C.panel2, fg=C.ink_dim, font=C.sans_b,
                            anchor="w", justify="left", padx=10, pady=6,
                            wraplength=1 if c else 1)
            cell.grid(row=0, column=c, sticky="nsew", padx=(0, 1), pady=(0, 1))
        for r, row in enumerate(data, start=1):
            bgc = C.panel if r % 2 else C.inset
            for c in range(ncol):
                txt = row[c] if c < len(row) else ""
                fg = C.hot2 if c == 0 and ncol > 1 else C.ink_dim
                fnt = C.mono_s if (c == 0 and ncol > 1) else C.sans_s
                cell = tk.Label(grid, text=txt, bg=bgc, fg=fg, font=fnt, anchor="nw",
                                justify="left", padx=10, pady=5)
                cell.grid(row=r, column=c, sticky="nsew", padx=(0, 1), pady=(0, 1))
                cell._is_wrapcell = (c > 0)
        grid._table_cols = ncol
        self._tables = getattr(self, "_tables", [])
        self._tables.append(grid)

    # -- resize / scroll --------------------------------------------------
    def _on_canvas_resize(self, event):
        self.canvas.itemconfigure(self._win, width=event.width)
        inner = max(320, event.width - 44)      # minus outer padding
        for lb in self._wraps:
            lb.configure(wraplength=inner)
        # wrap the descriptive column(s) of tables
        for grid in getattr(self, "_tables", []):
            ncol = grid._table_cols
            if ncol <= 1:
                col_w = inner - 20
            else:
                col_w = int(inner * 5 / (2 + 5 * (ncol - 1))) - 24
            for ch in grid.winfo_children():
                if getattr(ch, "_is_wrapcell", False):
                    ch.configure(wraplength=max(120, col_w))

    def _on_wheel(self, event):
        if getattr(event, "num", None) == 4:
            self.canvas.yview_scroll(-3, "units")
        elif getattr(event, "num", None) == 5:
            self.canvas.yview_scroll(3, "units")
        else:
            self.canvas.yview_scroll(int(-event.delta / 40), "units")

    def unbind_wheel(self):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.unbind_all(seq)
