"""Generate a Cadence Virtuoso-style schematic (SVG + high-res PNG) for the Hybrid SSPLL.

Clearly distinguishes:
  - Behavioral Python blocks (Ref Clock, SSPD, 8-bit ADC, DCO, FLL, Feedback)
  - Synthesizable Verilog RTL block (Programmable Digital PI Loop Filter: dlf.v)
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Polygon


SVG_CONTENT = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 780" width="1400" height="780">
  <defs>
    <pattern id="cadenceGrid" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="1" cy="1" r="0.9" fill="#1e293b" />
    </pattern>
    <marker id="wireArrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#38bdf8" />
    </marker>
    <marker id="fbArrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#fbbf24" />
    </marker>
    <marker id="ctrlArrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#a78bfa" />
    </marker>
  </defs>

  <!-- Cadence Virtuoso Dark Canvas -->
  <rect width="1400" height="780" fill="#090d16" />
  <rect width="1400" height="780" fill="url(#cadenceGrid)" />

  <!-- Title Block -->
  <rect x="20" y="16" width="1360" height="58" rx="4" fill="#0f172a" stroke="#334155" stroke-width="1.5" />
  <text x="38" y="42" fill="#f8fafc" font-family="Consolas, monospace" font-size="18" font-weight="bold">
    HYBRID SUB-SAMPLING PLL (SSPLL) WITH PROGRAMMABLE DIGITAL PI LOOP FILTER — BLOCK SCHEMATIC
  </text>
  <text x="38" y="62" fill="#94a3b8" font-family="Consolas, monospace" font-size="12">
    Ref: 100 MHz | Target: 2.4 GHz (N = 24) | Initial Offset: -80 MHz | FLL Handoff: |f_err| &lt; 5 MHz | DLF RTL: verilog/dlf.v (Q14.12)
  </text>

  <!-- 1. Reference Clock (100 MHz) -->
  <g id="ref_clock">
    <rect x="35" y="175" width="155" height="115" rx="6" fill="#11192c" stroke="#38bdf8" stroke-width="2" />
    <text x="112" y="198" text-anchor="middle" fill="#38bdf8" font-family="Consolas, monospace" font-size="12" font-weight="bold">1. REF CLOCK</text>
    <circle cx="112" cy="235" r="20" fill="none" stroke="#e2e8f0" stroke-width="1.8" />
    <polyline points="98,238 104,238 104,228 112,228 112,238 120,238 120,228 126,228" fill="none" stroke="#4ade80" stroke-width="1.8" />
    <text x="112" y="275" text-anchor="middle" fill="#cbd5e1" font-family="Consolas, monospace" font-size="11">f_ref = 100 MHz</text>
    <text x="112" y="306" text-anchor="middle" fill="#64748b" font-family="Consolas, monospace" font-size="10">[Behavioral Python]</text>
  </g>

  <!-- Wire: Ref -> SSPD -->
  <line x1="190" y1="232" x2="255" y2="232" stroke="#38bdf8" stroke-width="2.2" marker-end="url(#wireArrow)" />
  <text x="222" y="222" text-anchor="middle" fill="#94a3b8" font-family="Consolas, monospace" font-size="10">θ_ref</text>

  <!-- 2. Sub-Sampling Phase Detector (SSPD) -->
  <g id="sspd">
    <rect x="258" y="165" width="195" height="135" rx="6" fill="#11192c" stroke="#38bdf8" stroke-width="2" />
    <text x="355" y="188" text-anchor="middle" fill="#38bdf8" font-family="Consolas, monospace" font-size="12" font-weight="bold">2. SSPD</text>
    <!-- Switch + Hold Capacitor symbol -->
    <line x1="295" y1="230" x2="328" y2="230" stroke="#e2e8f0" stroke-width="2" />
    <line x1="328" y1="230" x2="352" y2="214" stroke="#fbbf24" stroke-width="2.2" />
    <line x1="355" y1="230" x2="395" y2="230" stroke="#e2e8f0" stroke-width="2" />
    <line x1="375" y1="230" x2="375" y2="252" stroke="#e2e8f0" stroke-width="1.8" />
    <line x1="362" y1="252" x2="388" y2="252" stroke="#e2e8f0" stroke-width="2" />
    <line x1="362" y1="259" x2="388" y2="259" stroke="#e2e8f0" stroke-width="2" />
    <line x1="375" y1="259" x2="375" y2="272" stroke="#e2e8f0" stroke-width="1.8" />
    <line x1="367" y1="272" x2="383" y2="272" stroke="#94a3b8" stroke-width="1.8" />
    <text x="355" y="290" text-anchor="middle" fill="#cbd5e1" font-family="Consolas, monospace" font-size="10">sin(2π·wrap(Nθ_ref-φ_dco))</text>
    <text x="355" y="155" text-anchor="middle" fill="#64748b" font-family="Consolas, monospace" font-size="10">[Behavioral Python]</text>
  </g>

  <!-- Wire: SSPD -> ADC -->
  <line x1="453" y1="232" x2="515" y2="232" stroke="#38bdf8" stroke-width="2.2" marker-end="url(#wireArrow)" />
  <text x="484" y="222" text-anchor="middle" fill="#94a3b8" font-family="Consolas, monospace" font-size="10">v_pd</text>

  <!-- 3. 8-bit ADC -->
  <g id="adc">
    <rect x="518" y="165" width="160" height="135" rx="6" fill="#11192c" stroke="#38bdf8" stroke-width="2" />
    <text x="598" y="188" text-anchor="middle" fill="#38bdf8" font-family="Consolas, monospace" font-size="12" font-weight="bold">3. 8-BIT ADC</text>
    <polygon points="560,232 585,210 638,210 638,254 585,254" fill="#0f172a" stroke="#e2e8f0" stroke-width="1.8" />
    <text x="605" y="236" text-anchor="middle" fill="#4ade80" font-family="Consolas, monospace" font-size="11" font-weight="bold">8b</text>
    <text x="598" y="274" text-anchor="middle" fill="#cbd5e1" font-family="Consolas, monospace" font-size="10">[-128, +127] signed</text>
    <text x="598" y="290" text-anchor="middle" fill="#94a3b8" font-family="Consolas, monospace" font-size="10">Noise: 1 LSB RMS</text>
    <text x="598" y="316" text-anchor="middle" fill="#64748b" font-family="Consolas, monospace" font-size="10">[Behavioral Python]</text>
  </g>

  <!-- Wire: ADC -> DLF -->
  <line x1="678" y1="232" x2="742" y2="232" stroke="#38bdf8" stroke-width="2.2" marker-end="url(#wireArrow)" />
  <text x="710" y="220" text-anchor="middle" fill="#4ade80" font-family="Consolas, monospace" font-size="10">v[7:0]</text>

  <!-- 4. Programmable Digital PI Loop Filter (VERILOG RTL) -->
  <g id="dlf">
    <rect x="745" y="140" width="270" height="185" rx="6" fill="#0d211b" stroke="#4ade80" stroke-width="2.5" />
    <text x="880" y="164" text-anchor="middle" fill="#4ade80" font-family="Consolas, monospace" font-size="12" font-weight="bold">
      4. PROGRAMMABLE PI DLF
    </text>
    <text x="880" y="182" text-anchor="middle" fill="#86efac" font-family="Consolas, monospace" font-size="10">
      [VERILOG RTL: verilog/dlf.v | Q14.12]
    </text>
    <!-- P path -->
    <rect x="765" y="198" width="105" height="32" rx="4" fill="#11192c" stroke="#38bdf8" stroke-width="1.3" />
    <text x="817" y="218" text-anchor="middle" fill="#e2e8f0" font-family="Consolas, monospace" font-size="10">Kp: v &gt;&gt;&gt; kp_sh</text>
    <!-- I path -->
    <rect x="765" y="242" width="105" height="36" rx="4" fill="#11192c" stroke="#38bdf8" stroke-width="1.3" />
    <text x="817" y="258" text-anchor="middle" fill="#e2e8f0" font-family="Consolas, monospace" font-size="10">Ki: v &gt;&gt;&gt; ki_sh</text>
    <text x="817" y="272" text-anchor="middle" fill="#94a3b8" font-family="Consolas, monospace" font-size="9">+ I_acc (Z^-1)</text>
    <!-- Sum + Sat -->
    <circle cx="910" cy="238" r="15" fill="#11192c" stroke="#4ade80" stroke-width="1.5" />
    <text x="910" y="243" text-anchor="middle" fill="#4ade80" font-family="Consolas, monospace" font-size="15" font-weight="bold">+</text>
    <rect x="942" y="220" width="58" height="36" rx="4" fill="#11192c" stroke="#fbbf24" stroke-width="1.3" />
    <text x="971" y="236" text-anchor="middle" fill="#fbbf24" font-family="Consolas, monospace" font-size="9">SAT</text>
    <text x="971" y="249" text-anchor="middle" fill="#cbd5e1" font-family="Consolas, monospace" font-size="9">12b</text>
    <line x1="870" y1="214" x2="896" y2="232" stroke="#e2e8f0" stroke-width="1.3" />
    <line x1="870" y1="260" x2="896" y2="244" stroke="#e2e8f0" stroke-width="1.3" />
    <line x1="925" y1="238" x2="942" y2="238" stroke="#e2e8f0" stroke-width="1.3" />
    <text x="880" y="302" text-anchor="middle" fill="#cbd5e1" font-family="Consolas, monospace" font-size="10">
      NARROW(5,12) | MED(3,9) | WIDE(2,7)
    </text>
  </g>

  <!-- MUX (FLL vs SSPLL Handoff) -->
  <g id="mux">
    <polygon points="1062,212 1098,226 1098,286 1062,300" fill="#1e1b4b" stroke="#a78bfa" stroke-width="2" />
    <text x="1080" y="260" text-anchor="middle" fill="#e2e8f0" font-family="Consolas, monospace" font-size="10" font-weight="bold">MUX</text>
    <line x1="1015" y1="238" x2="1060" y2="238" stroke="#38bdf8" stroke-width="2.2" marker-end="url(#wireArrow)" />
    <text x="1038" y="226" text-anchor="middle" fill="#4ade80" font-family="Consolas, monospace" font-size="10">u_pi</text>
  </g>

  <!-- Wire: MUX -> DCO -->
  <line x1="1098" y1="256" x2="1152" y2="256" stroke="#38bdf8" stroke-width="2.2" marker-end="url(#wireArrow)" />
  <text x="1125" y="244" text-anchor="middle" fill="#fbbf24" font-family="Consolas, monospace" font-size="10">u[11:0]</text>

  <!-- 5. Digitally Controlled Oscillator (DCO) -->
  <g id="dco">
    <rect x="1155" y="165" width="180" height="150" rx="6" fill="#11192c" stroke="#38bdf8" stroke-width="2" />
    <text x="1245" y="188" text-anchor="middle" fill="#38bdf8" font-family="Consolas, monospace" font-size="12" font-weight="bold">5. DCO (2.4 GHz)</text>
    <!-- LC Tank + Oscillator circle -->
    <circle cx="1245" cy="232" r="22" fill="#0f172a" stroke="#fbbf24" stroke-width="1.8" />
    <path d="M 1232 232 Q 1238 218 1245 232 T 1258 232" fill="none" stroke="#fbbf24" stroke-width="1.8" />
    <text x="1245" y="272" text-anchor="middle" fill="#cbd5e1" font-family="Consolas, monospace" font-size="10">K_dco = 100 kHz/LSB</text>
    <text x="1245" y="288" text-anchor="middle" fill="#94a3b8" font-family="Consolas, monospace" font-size="10">PN: 0.001 cyc RMS</text>
    <text x="1245" y="304" text-anchor="middle" fill="#94a3b8" font-family="Consolas, monospace" font-size="10">f_free = 2.32 GHz</text>
    <text x="1245" y="330" text-anchor="middle" fill="#64748b" font-family="Consolas, monospace" font-size="10">[Behavioral Python]</text>
  </g>

  <!-- Output Wire -->
  <line x1="1335" y1="240" x2="1382" y2="240" stroke="#fbbf24" stroke-width="2.4" marker-end="url(#fbArrow)" />
  <text x="1362" y="226" text-anchor="middle" fill="#fbbf24" font-family="Consolas, monospace" font-size="11" font-weight="bold">2.4 GHz</text>

  <!-- 6. FLL Assistance Block -->
  <g id="fll">
    <rect x="745" y="385" width="270" height="115" rx="6" fill="#11192c" stroke="#a78bfa" stroke-width="2" />
    <text x="880" y="408" text-anchor="middle" fill="#a78bfa" font-family="Consolas, monospace" font-size="12" font-weight="bold">
      6. FLL ACQUISITION ASSIST
    </text>
    <text x="880" y="430" text-anchor="middle" fill="#cbd5e1" font-family="Consolas, monospace" font-size="10">
      Initial Offset: -80 MHz → Handoff &lt; 5 MHz
    </text>
    <text x="880" y="448" text-anchor="middle" fill="#94a3b8" font-family="Consolas, monospace" font-size="10">
      Window = 4 cycles | Dwell = 5 checks
    </text>
    <text x="880" y="466" text-anchor="middle" fill="#86efac" font-family="Consolas, monospace" font-size="10">
      Bumpless Preload: I_acc ← u_fll
    </text>
    <text x="880" y="486" text-anchor="middle" fill="#64748b" font-family="Consolas, monospace" font-size="10">
      [Behavioral Python]
    </text>
  </g>

  <!-- FLL to MUX and Bumpless Preload wires -->
  <path d="M 1015 430 L 1080 430 L 1080 296" fill="none" stroke="#a78bfa" stroke-width="2" marker-end="url(#ctrlArrow)" />
  <text x="1032" y="370" text-anchor="middle" fill="#a78bfa" font-family="Consolas, monospace" font-size="10">u_fll / sel</text>
  <line x1="880" y1="385" x2="880" y2="328" stroke="#86efac" stroke-width="1.6" stroke-dasharray="4 3" marker-end="url(#ctrlArrow)" />
  <text x="922" y="356" fill="#86efac" font-family="Consolas, monospace" font-size="9">preload</text>

  <!-- 7. Feedback Path (N = 24) -->
  <path d="M 1355 240 L 1355 545 L 355 545 L 355 303" fill="none" stroke="#fbbf24" stroke-width="2.2" marker-end="url(#fbArrow)" />
  <path d="M 1245 545 L 1245 455 L 1018 455" fill="none" stroke="#fbbf24" stroke-width="1.8" marker-end="url(#fbArrow)" />
  <rect x="655" y="527" width="250" height="36" rx="4" fill="#0f172a" stroke="#fbbf24" stroke-width="1.5" />
  <text x="780" y="550" text-anchor="middle" fill="#fbbf24" font-family="Consolas, monospace" font-size="11" font-weight="bold">
    7. FEEDBACK PATH (φ_dco, N = 24)
  </text>

  <!-- Legend & Mode Table -->
  <rect x="20" y="590" width="1360" height="172" rx="6" fill="#0f172a" stroke="#334155" stroke-width="1.5" />
  <text x="38" y="616" fill="#f8fafc" font-family="Consolas, monospace" font-size="13" font-weight="bold">LEGEND &amp; IMPLEMENTATION BOUNDARY</text>
  <rect x="38" y="632" width="16" height="16" fill="#11192c" stroke="#38bdf8" stroke-width="2" />
  <text x="64" y="645" fill="#cbd5e1" font-family="Consolas, monospace" font-size="11">Behavioral Python Model Block (100 MHz discrete-time simulation)</text>
  <rect x="38" y="660" width="16" height="16" fill="#0d211b" stroke="#4ade80" stroke-width="2" />
  <text x="64" y="673" fill="#86efac" font-family="Consolas, monospace" font-size="11">Synthesizable Verilog RTL Block (verilog/dlf.v) + Python Q14.12 Match (6,754/6,754)</text>
  <line x1="38" y1="696" x2="62" y2="696" stroke="#fbbf24" stroke-width="2.2" />
  <text x="70" y="700" fill="#fbbf24" font-family="Consolas, monospace" font-size="11">2.4 GHz DCO Output / Feedback Phase Path</text>
  <line x1="38" y1="724" x2="62" y2="724" stroke="#a78bfa" stroke-width="2" />
  <text x="70" y="728" fill="#a78bfa" font-family="Consolas, monospace" font-size="11">FLL Coarse Control &amp; Handoff Selection (&lt; 5 MHz)</text>
  <text x="38" y="750" fill="#94a3b8" font-family="Consolas, monospace" font-size="10">
    Disclaimer: Behavioral &amp; RTL simulation only. No transistor-level Cadence Spectre simulation, synthesis, or silicon validation claimed.
  </text>

  <!-- Programmable PI Table inside Legend -->
  <rect x="850" y="608" width="510" height="138" rx="4" fill="#11192c" stroke="#1e293b" stroke-width="1.2" />
  <text x="870" y="630" fill="#38bdf8" font-family="Consolas, monospace" font-size="12" font-weight="bold">
    PROGRAMMABLE PI MODES (dlf.v / loop_filter.py)
  </text>
  <text x="870" y="655" fill="#e2e8f0" font-family="Consolas, monospace" font-size="11">
    NARROW : Kp = 2^-5 (kp_sh=5), Ki = 2^-12 (ki_sh=12) | BW = 0.416 MHz
  </text>
  <text x="870" y="680" fill="#e2e8f0" font-family="Consolas, monospace" font-size="11">
    MEDIUM : Kp = 2^-3 (kp_sh=3), Ki = 2^-9  (ki_sh=9)  | BW = 1.619 MHz
  </text>
  <text x="870" y="705" fill="#e2e8f0" font-family="Consolas, monospace" font-size="11">
    WIDE   : Kp = 2^-2 (kp_sh=2), Ki = 2^-7  (ki_sh=7)  | BW = 3.266 MHz
  </text>
  <text x="870" y="732" fill="#94a3b8" font-family="Consolas, monospace" font-size="10">
    Output Saturation: Signed 12-bit [-2048, +2047] | Integrator: Q14.12
  </text>
</svg>
"""


def render_png(png_path: Path) -> None:
    """Render a matching high-resolution Cadence-style PNG schematic via Matplotlib."""
    fig, ax = plt.subplots(figsize=(14, 7.8), dpi=200)
    fig.patch.set_facecolor("#090d16")
    ax.set_facecolor("#090d16")
    ax.set_xlim(0, 1400)
    ax.set_ylim(780, 0)
    ax.axis("off")

    # Subtle Cadence dot grid
    xs = range(20, 1390, 25)
    ys = range(20, 770, 25)
    gx, gy = zip(*[(x, y) for x in xs for y in ys])
    ax.scatter(gx, gy, s=1.2, color="#1e293b", zorder=0)

    def box(x, y, w, h, fc="#11192c", ec="#38bdf8", lw=1.8):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=6",
                           facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2)
        ax.add_patch(p)

    # Title banner
    box(20, 16, 1360, 58, fc="#0f172a", ec="#334155", lw=1.5)
    ax.text(38, 40, "HYBRID SUB-SAMPLING PLL (SSPLL) WITH PROGRAMMABLE DIGITAL PI LOOP FILTER — BLOCK SCHEMATIC",
            color="#f8fafc", fontsize=11.5, fontweight="bold", family="monospace")
    ax.text(38, 60, "Ref: 100 MHz | Target: 2.4 GHz (N = 24) | Initial Offset: -80 MHz | FLL Handoff: |f_err| < 5 MHz | DLF RTL: verilog/dlf.v (Q14.12)",
            color="#94a3b8", fontsize=8.5, family="monospace")

    # 1. Ref Clock
    box(35, 175, 155, 115)
    ax.text(112, 198, "1. REF CLOCK", ha="center", color="#38bdf8", fontsize=9.5, fontweight="bold", family="monospace")
    ax.add_patch(Circle((112, 235), 20, fill=False, edgecolor="#e2e8f0", lw=1.5, zorder=3))
    ax.plot([98, 104, 104, 112, 112, 120, 120, 126], [238, 238, 228, 228, 238, 238, 228, 228], color="#4ade80", lw=1.5, zorder=4)
    ax.text(112, 275, "f_ref = 100 MHz", ha="center", color="#cbd5e1", fontsize=8.5, family="monospace")
    ax.text(112, 306, "[Behavioral Python]", ha="center", color="#64748b", fontsize=7.5, family="monospace")

    # 2. SSPD
    box(258, 165, 195, 135)
    ax.text(355, 188, "2. SSPD", ha="center", color="#38bdf8", fontsize=9.5, fontweight="bold", family="monospace")
    ax.plot([295, 328], [230, 230], color="#e2e8f0", lw=1.6, zorder=3)
    ax.plot([328, 352], [230, 214], color="#fbbf24", lw=1.8, zorder=3)
    ax.plot([355, 395], [230, 230], color="#e2e8f0", lw=1.6, zorder=3)
    ax.plot([375, 375], [230, 252], color="#e2e8f0", lw=1.4, zorder=3)
    ax.plot([362, 388], [252, 252], color="#e2e8f0", lw=1.8, zorder=3)
    ax.plot([362, 388], [259, 259], color="#e2e8f0", lw=1.8, zorder=3)
    ax.plot([375, 375], [259, 272], color="#e2e8f0", lw=1.4, zorder=3)
    ax.plot([367, 383], [272, 272], color="#94a3b8", lw=1.6, zorder=3)
    ax.text(355, 290, "sin(2π·wrap(Nθ_ref-φ_dco))", ha="center", color="#cbd5e1", fontsize=7.5, family="monospace")
    ax.text(355, 155, "[Behavioral Python]", ha="center", color="#64748b", fontsize=7.5, family="monospace")

    # 3. 8-bit ADC
    box(518, 165, 160, 135)
    ax.text(598, 188, "3. 8-BIT ADC", ha="center", color="#38bdf8", fontsize=9.5, fontweight="bold", family="monospace")
    ax.add_patch(Polygon([[560, 232], [585, 210], [638, 210], [638, 254], [585, 254]],
                         facecolor="#0f172a", edgecolor="#e2e8f0", lw=1.5, zorder=3))
    ax.text(605, 236, "8b", ha="center", color="#4ade80", fontsize=9, fontweight="bold", family="monospace", zorder=4)
    ax.text(598, 274, "[-128, +127] signed", ha="center", color="#cbd5e1", fontsize=7.8, family="monospace")
    ax.text(598, 290, "Noise: 1 LSB RMS", ha="center", color="#94a3b8", fontsize=7.8, family="monospace")
    ax.text(598, 316, "[Behavioral Python]", ha="center", color="#64748b", fontsize=7.5, family="monospace")

    # 4. Programmable PI DLF (Verilog RTL)
    box(745, 140, 270, 185, fc="#0d211b", ec="#4ade80", lw=2.2)
    ax.text(880, 164, "4. PROGRAMMABLE PI DLF", ha="center", color="#4ade80", fontsize=9.5, fontweight="bold", family="monospace")
    ax.text(880, 182, "[VERILOG RTL: verilog/dlf.v | Q14.12]", ha="center", color="#86efac", fontsize=7.5, family="monospace")
    box(765, 198, 105, 32, fc="#11192c", ec="#38bdf8", lw=1.1)
    ax.text(817, 218, "Kp: v >>> kp_sh", ha="center", color="#e2e8f0", fontsize=7.5, family="monospace", zorder=4)
    box(765, 242, 105, 36, fc="#11192c", ec="#38bdf8", lw=1.1)
    ax.text(817, 258, "Ki: v >>> ki_sh", ha="center", color="#e2e8f0", fontsize=7.5, family="monospace", zorder=4)
    ax.text(817, 272, "+ I_acc (Z^-1)", ha="center", color="#94a3b8", fontsize=7, family="monospace", zorder=4)
    ax.add_patch(Circle((910, 238), 15, facecolor="#11192c", edgecolor="#4ade80", lw=1.3, zorder=3))
    ax.text(910, 243, "+", ha="center", color="#4ade80", fontsize=12, fontweight="bold", family="monospace", zorder=4)
    box(942, 220, 58, 36, fc="#11192c", ec="#fbbf24", lw=1.1)
    ax.text(971, 236, "SAT", ha="center", color="#fbbf24", fontsize=7.5, family="monospace", zorder=4)
    ax.text(971, 249, "12b", ha="center", color="#cbd5e1", fontsize=7.5, family="monospace", zorder=4)
    ax.plot([870, 896], [214, 232], color="#e2e8f0", lw=1.2, zorder=3)
    ax.plot([870, 896], [260, 244], color="#e2e8f0", lw=1.2, zorder=3)
    ax.plot([925, 942], [238, 238], color="#e2e8f0", lw=1.2, zorder=3)
    ax.text(880, 304, "NARROW(5,12) | MED(3,9) | WIDE(2,7)", ha="center", color="#cbd5e1", fontsize=7.5, family="monospace")

    # MUX
    ax.add_patch(Polygon([[1062, 212], [1098, 226], [1098, 286], [1062, 300]],
                         facecolor="#1e1b4b", edgecolor="#a78bfa", lw=1.8, zorder=3))
    ax.text(1080, 260, "MUX", ha="center", color="#e2e8f0", fontsize=8, fontweight="bold", family="monospace", zorder=4)

    # 5. DCO
    box(1155, 165, 180, 150)
    ax.text(1245, 188, "5. DCO (2.4 GHz)", ha="center", color="#38bdf8", fontsize=9.5, fontweight="bold", family="monospace")
    ax.add_patch(Circle((1245, 232), 22, facecolor="#0f172a", edgecolor="#fbbf24", lw=1.5, zorder=3))
    ax.text(1245, 237, "~", ha="center", color="#fbbf24", fontsize=16, fontweight="bold", family="monospace", zorder=4)
    ax.text(1245, 272, "K_dco = 100 kHz/LSB", ha="center", color="#cbd5e1", fontsize=7.8, family="monospace")
    ax.text(1245, 288, "PN: 0.001 cyc RMS", ha="center", color="#94a3b8", fontsize=7.8, family="monospace")
    ax.text(1245, 304, "f_free = 2.32 GHz", ha="center", color="#94a3b8", fontsize=7.8, family="monospace")
    ax.text(1245, 330, "[Behavioral Python]", ha="center", color="#64748b", fontsize=7.5, family="monospace")

    # 6. FLL
    box(745, 385, 270, 115, ec="#a78bfa")
    ax.text(880, 408, "6. FLL ACQUISITION ASSIST", ha="center", color="#a78bfa", fontsize=9.5, fontweight="bold", family="monospace")
    ax.text(880, 430, "Initial Offset: -80 MHz -> Handoff < 5 MHz", ha="center", color="#cbd5e1", fontsize=7.5, family="monospace")
    ax.text(880, 448, "Window = 4 cycles | Dwell = 5 checks", ha="center", color="#94a3b8", fontsize=7.5, family="monospace")
    ax.text(880, 466, "Bumpless Preload: I_acc <- u_fll", ha="center", color="#86efac", fontsize=7.5, family="monospace")
    ax.text(880, 486, "[Behavioral Python]", ha="center", color="#64748b", fontsize=7.5, family="monospace")

    # Arrows
    arrow_kw = dict(arrowstyle="-|>", color="#38bdf8", lw=1.8, mutation_scale=12)
    ax.annotate("", xy=(258, 232), xytext=(190, 232), arrowprops=arrow_kw)
    ax.text(224, 222, "θ_ref", ha="center", color="#94a3b8", fontsize=8, family="monospace")
    ax.annotate("", xy=(518, 232), xytext=(453, 232), arrowprops=arrow_kw)
    ax.text(485, 222, "v_pd", ha="center", color="#94a3b8", fontsize=8, family="monospace")
    ax.annotate("", xy=(745, 232), xytext=(678, 232), arrowprops=arrow_kw)
    ax.text(712, 220, "v[7:0]", ha="center", color="#4ade80", fontsize=8, family="monospace")
    ax.annotate("", xy=(1062, 238), xytext=(1015, 238), arrowprops=arrow_kw)
    ax.text(1038, 226, "u_pi", ha="center", color="#4ade80", fontsize=8, family="monospace")
    ax.annotate("", xy=(1155, 256), xytext=(1098, 256), arrowprops=arrow_kw)
    ax.text(1126, 244, "u[11:0]", ha="center", color="#fbbf24", fontsize=8, family="monospace")
    ax.annotate("", xy=(1382, 240), xytext=(1335, 240), arrowprops=dict(arrowstyle="-|>", color="#fbbf24", lw=2.0, mutation_scale=12))
    ax.text(1360, 226, "2.4 GHz", ha="center", color="#fbbf24", fontsize=8.5, fontweight="bold", family="monospace")

    # FLL wires
    ax.plot([1015, 1080, 1080], [430, 430, 296], color="#a78bfa", lw=1.6)
    ax.annotate("", xy=(1080, 294), xytext=(1080, 310), arrowprops=dict(arrowstyle="-|>", color="#a78bfa", lw=1.6, mutation_scale=11))
    ax.text(1030, 370, "u_fll / sel", ha="center", color="#a78bfa", fontsize=7.5, family="monospace")
    ax.annotate("", xy=(880, 326), xytext=(880, 385), arrowprops=dict(arrowstyle="-|>", color="#86efac", lw=1.3, ls="--", mutation_scale=10))
    ax.text(920, 356, "preload", color="#86efac", fontsize=7.5, family="monospace")

    # 7. Feedback path
    ax.plot([1355, 1355, 355, 355], [240, 545, 545, 305], color="#fbbf24", lw=1.8)
    ax.annotate("", xy=(355, 301), xytext=(355, 320), arrowprops=dict(arrowstyle="-|>", color="#fbbf24", lw=1.8, mutation_scale=12))
    ax.plot([1245, 1245, 1018], [545, 455, 455], color="#fbbf24", lw=1.5)
    ax.annotate("", xy=(1016, 455), xytext=(1035, 455), arrowprops=dict(arrowstyle="-|>", color="#fbbf24", lw=1.5, mutation_scale=11))
    box(655, 527, 250, 36, fc="#0f172a", ec="#fbbf24", lw=1.3)
    ax.text(780, 550, "7. FEEDBACK PATH (φ_dco, N = 24)", ha="center", color="#fbbf24", fontsize=8.5, fontweight="bold", family="monospace", zorder=4)

    # Legend
    box(20, 590, 1360, 172, fc="#0f172a", ec="#334155", lw=1.4)
    ax.text(38, 616, "LEGEND & IMPLEMENTATION BOUNDARY", color="#f8fafc", fontsize=10, fontweight="bold", family="monospace")
    box(38, 632, 16, 16, fc="#11192c", ec="#38bdf8", lw=1.5)
    ax.text(64, 645, "Behavioral Python Model Block (100 MHz discrete-time simulation)", color="#cbd5e1", fontsize=8.5, family="monospace")
    box(38, 660, 16, 16, fc="#0d211b", ec="#4ade80", lw=1.5)
    ax.text(64, 673, "Synthesizable Verilog RTL Block (verilog/dlf.v) + Python Q14.12 Match (6,754/6,754)", color="#86efac", fontsize=8.5, family="monospace")
    ax.plot([38, 62], [696, 696], color="#fbbf24", lw=2)
    ax.text(70, 700, "2.4 GHz DCO Output / Feedback Phase Path", color="#fbbf24", fontsize=8.5, family="monospace")
    ax.plot([38, 62], [724, 724], color="#a78bfa", lw=2)
    ax.text(70, 728, "FLL Coarse Control & Handoff Selection (< 5 MHz)", color="#a78bfa", fontsize=8.5, family="monospace")
    ax.text(38, 750, "Disclaimer: Behavioral & RTL simulation only. No transistor-level Cadence Spectre simulation, synthesis, or silicon validation claimed.",
            color="#94a3b8", fontsize=7.5, family="monospace")

    box(850, 608, 510, 138, fc="#11192c", ec="#1e293b", lw=1.2)
    ax.text(870, 630, "PROGRAMMABLE PI MODES (dlf.v / loop_filter.py)", color="#38bdf8", fontsize=9, fontweight="bold", family="monospace")
    ax.text(870, 655, "NARROW : Kp = 2^-5 (kp_sh=5), Ki = 2^-12 (ki_sh=12) | BW = 0.416 MHz", color="#e2e8f0", fontsize=8, family="monospace")
    ax.text(870, 680, "MEDIUM : Kp = 2^-3 (kp_sh=3), Ki = 2^-9  (ki_sh=9)  | BW = 1.619 MHz", color="#e2e8f0", fontsize=8, family="monospace")
    ax.text(870, 705, "WIDE   : Kp = 2^-2 (kp_sh=2), Ki = 2^-7  (ki_sh=7)  | BW = 3.266 MHz", color="#e2e8f0", fontsize=8, family="monospace")
    ax.text(870, 732, "Output Saturation: Signed 12-bit [-2048, +2047] | Integrator: Q14.12", color="#94a3b8", fontsize=7.5, family="monospace")

    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(png_path, dpi=200, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "results" / "schematic"
    out_dir.mkdir(parents=True, exist_ok=True)
    svg_path = out_dir / "hybrid_sspll_schematic.svg"
    png_path = out_dir / "hybrid_sspll_schematic.png"

    svg_path.write_text(SVG_CONTENT, encoding="utf-8")
    render_png(png_path)
    print(f"Generated SVG: {svg_path}")
    print(f"Generated PNG: {png_path}")


if __name__ == "__main__":
    main()
