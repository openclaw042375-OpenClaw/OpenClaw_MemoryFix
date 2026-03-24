"""Generate PDF guide from README.md using fpdf2 (no external C libs needed)."""
import os
import re
from fpdf import FPDF

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
README_PATH = os.path.join(SCRIPT_DIR, "README.md")
OUTPUT_PATH = os.path.join(SCRIPT_DIR, "OpenClaw_MemoryFix_Guide.pdf")


class GuidePDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(120, 120, 120)
            self.cell(0, 8, "OpenClaw Memory Fix Guide", align="R")
            self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")

    def chapter_title(self, title, level=1):
        sizes = {1: 20, 2: 15, 3: 12}
        size = sizes.get(level, 11)
        self.set_font("Helvetica", "B", size)

        if level == 1:
            self.set_text_color(30, 41, 59)
        elif level == 2:
            self.set_text_color(30, 64, 175)
        else:
            self.set_text_color(51, 65, 85)

        self.ln(4)
        self.multi_cell(0, size * 0.55, title)

        if level == 1:
            self.set_draw_color(37, 99, 235)
            self.set_line_width(0.8)
            self.line(10, self.get_y() + 1, 200, self.get_y() + 1)
            self.ln(4)
        elif level == 2:
            self.set_draw_color(226, 232, 240)
            self.set_line_width(0.4)
            self.line(10, self.get_y() + 1, 200, self.get_y() + 1)
            self.ln(3)
        else:
            self.ln(2)

    def body_text(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(26, 26, 26)
        # Handle bold markers
        if "**" not in text:
            self.multi_cell(0, 5.5, text)
        else:
            self.write_rich_text(text)
            self.ln(5.5)

    def write_rich_text(self, text):
        """Write text with **bold** and `code` support."""
        parts = re.split(r'(\*\*.*?\*\*|`.*?`)', text)
        for part in parts:
            if part.startswith("**") and part.endswith("**"):
                self.set_font("Helvetica", "B", 10)
                self.write(5.5, part[2:-2])
                self.set_font("Helvetica", "", 10)
            elif part.startswith("`") and part.endswith("`"):
                self.set_font("Courier", "", 9)
                self.set_text_color(30, 64, 175)
                self.write(5.5, part[1:-1])
                self.set_font("Helvetica", "", 10)
                self.set_text_color(26, 26, 26)
            else:
                self.write(5.5, part)

    def code_block(self, code):
        self.set_fill_color(15, 23, 42)
        self.set_text_color(226, 232, 240)
        self.set_font("Courier", "", 8)

        lines = code.split("\n")
        # Calculate block height
        block_h = len(lines) * 4.5 + 6

        # Check if we need a page break
        if self.get_y() + block_h > 270:
            self.add_page()

        y_start = self.get_y()
        self.rect(10, y_start, 190, block_h, "F")

        self.set_xy(13, y_start + 3)
        for i, line in enumerate(lines):
            self.set_x(13)
            # Truncate very long lines
            if len(line) > 95:
                line = line[:92] + "..."
            self.cell(0, 4.5, line)
            if i < len(lines) - 1:
                self.ln(4.5)

        self.set_y(y_start + block_h + 3)
        self.set_text_color(26, 26, 26)

    def bullet_point(self, text, indent=0):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(26, 26, 26)
        x = 14 + indent
        self.set_x(x)
        self.cell(4, 5.5, "-")  # bullet char
        self.set_x(x + 5)
        # Handle bold in bullets
        if "**" in text or "`" in text:
            self.write_rich_text(text)
            self.ln(5.5)
        else:
            self.multi_cell(190 - x - 5, 5.5, text)

    def numbered_item(self, number, text):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(30, 64, 175)
        self.set_x(14)
        self.cell(8, 5.5, f"{number}.")
        self.set_font("Helvetica", "", 10)
        self.set_text_color(26, 26, 26)
        if "**" in text or "`" in text:
            self.write_rich_text(text)
            self.ln(5.5)
        else:
            self.multi_cell(168, 5.5, text)

    def blockquote(self, text):
        self.set_fill_color(239, 246, 255)
        self.set_draw_color(37, 99, 235)

        y = self.get_y()
        # Estimate height
        self.set_font("Helvetica", "I", 9)
        lines = len(text) // 80 + 1
        h = max(lines * 5 + 6, 12)

        self.rect(10, y, 190, h, "F")
        self.set_line_width(1)
        self.line(10, y, 10, y + h)

        self.set_text_color(30, 64, 175)
        self.set_xy(15, y + 3)
        self.multi_cell(180, 5, text)
        self.set_y(y + h + 2)
        self.set_text_color(26, 26, 26)

    def table_row(self, cells, header=False):
        if header:
            self.set_fill_color(30, 64, 175)
            self.set_text_color(255, 255, 255)
            self.set_font("Helvetica", "B", 8)
        else:
            self.set_font("Helvetica", "", 8)
            self.set_text_color(26, 26, 26)

        n = len(cells)
        w = 190 / n
        for cell in cells:
            clean = re.sub(r'\*\*|`', '', cell.strip())
            self.cell(w, 7, clean, border=1, fill=header)
        self.ln()

    def separator(self):
        self.ln(2)
        self.set_draw_color(226, 232, 240)
        self.set_line_width(0.3)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)


def sanitize(text):
    """Replace Unicode chars that core PDF fonts can't handle."""
    replacements = {
        "\u2014": "--",   # em dash
        "\u2013": "-",    # en dash
        "\u2018": "'",    # left single quote
        "\u2019": "'",    # right single quote
        "\u201c": '"',    # left double quote
        "\u201d": '"',    # right double quote
        "\u2026": "...",  # ellipsis
        "\u2022": "-",    # bullet
        "\u00a0": " ",    # non-breaking space
        # Box-drawing characters
        "\u2502": "|",    # vertical line
        "\u2500": "-",    # horizontal line
        "\u250c": "+",    # top-left corner
        "\u2510": "+",    # top-right corner
        "\u2514": "+",    # bottom-left corner
        "\u2518": "+",    # bottom-right corner
        "\u251c": "+",    # left tee
        "\u2524": "+",    # right tee
        "\u252c": "+",    # top tee
        "\u2534": "+",    # bottom tee
        "\u253c": "+",    # cross
        "\u2551": "|",    # double vertical
        "\u2550": "=",    # double horizontal
        "\u2553": "+",
        "\u2554": "+",
        "\u2557": "+",
        "\u255a": "+",
        "\u255d": "+",
        "\u2560": "+",
        "\u2563": "+",
        "\u2566": "+",
        "\u2569": "+",
        "\u256c": "+",
        "\u2577": "|",
        "\u25bc": "v",    # down arrow
        "\u25b6": ">",    # right arrow
        "\u25b2": "^",    # up arrow
        "\u25c0": "<",    # left arrow
        "\u2191": "^",    # up arrow
        "\u2193": "v",    # down arrow
        "\u2190": "<-",   # left arrow
        "\u2192": "->",   # right arrow
        "\u25b3": "^",
        "\u25bd": "v",
        "\u2581": "_",
        "\u2588": "#",
        "\u2580": "=",
        "\u2584": "_",
        "\u258c": "|",
        "\u2590": "|",
        "\u2591": ".",
        "\u2592": ":",
        "\u2593": "#",
        "\u2574": "-",
        "\u2575": "|",
        "\u2576": "-",
        "\u2577": "|",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    # Catch any remaining non-latin-1 chars
    result = []
    for ch in text:
        try:
            ch.encode('latin-1')
            result.append(ch)
        except UnicodeEncodeError:
            result.append('?')
    return ''.join(result)


def parse_and_render(pdf, readme_path):
    with open(readme_path, "r", encoding="utf-8") as f:
        lines = [sanitize(l) for l in f.readlines()]

    i = 0
    in_code = False
    code_buf = []
    in_table = False
    table_header_done = False

    while i < len(lines):
        line = lines[i].rstrip("\n")

        # Code blocks
        if line.startswith("```"):
            if in_code:
                pdf.code_block("\n".join(code_buf))
                code_buf = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue

        if in_code:
            code_buf.append(line)
            i += 1
            continue

        # Table detection
        if "|" in line and line.strip().startswith("|"):
            cells = [c.strip() for c in line.split("|")[1:-1]]
            # Skip separator rows
            if all(re.match(r'^[-:]+$', c) for c in cells):
                i += 1
                continue
            if not in_table:
                in_table = True
                table_header_done = False
                pdf.table_row(cells, header=True)
                table_header_done = True
            else:
                pdf.table_row(cells, header=False)
            i += 1
            continue
        else:
            in_table = False
            table_header_done = False

        # Headings
        if line.startswith("### "):
            pdf.chapter_title(line[4:], level=3)
            i += 1
            continue
        if line.startswith("## "):
            pdf.chapter_title(line[3:], level=2)
            i += 1
            continue
        if line.startswith("# "):
            pdf.chapter_title(line[2:], level=1)
            i += 1
            continue

        # Horizontal rule
        if line.strip() == "---":
            pdf.separator()
            i += 1
            continue

        # Blockquote
        if line.startswith("> "):
            text = line[2:]
            pdf.blockquote(text)
            i += 1
            continue

        # Numbered lists
        m = re.match(r'^(\d+)\.\s+(.*)', line)
        if m:
            pdf.numbered_item(m.group(1), m.group(2))
            i += 1
            continue

        # Bullet points
        if line.startswith("- "):
            pdf.bullet_point(line[2:])
            i += 1
            continue

        # Empty lines
        if line.strip() == "":
            pdf.ln(3)
            i += 1
            continue

        # Regular text
        pdf.body_text(line)
        i += 1


def main():
    pdf = GuidePDF()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    # Title page
    pdf.add_page()
    pdf.ln(40)
    pdf.set_font("Helvetica", "B", 28)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 15, "OpenClaw Memory Fix", align="C")
    pdf.ln(18)
    pdf.set_font("Helvetica", "", 16)
    pdf.set_text_color(30, 64, 175)
    pdf.cell(0, 10, "3-Layer Memory Stack Guide", align="C")
    pdf.ln(15)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(0, 8, "LCM  +  LanceDB  +  QMD", align="C")
    pdf.ln(30)

    pdf.set_draw_color(37, 99, 235)
    pdf.set_line_width(0.8)
    pdf.line(60, pdf.get_y(), 150, pdf.get_y())
    pdf.ln(15)

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 7, "Tune short-term retention with LCM", align="C")
    pdf.ln(7)
    pdf.cell(0, 7, "Add semantic cross-session recall with LanceDB", align="C")
    pdf.ln(7)
    pdf.cell(
        0,
        7,
        "Enable hybrid deep retrieval across all workspaces with QMD via MCP",
        align="C",
    )
    pdf.ln(7)
    pdf.cell(0, 7, "Fully local search. No API costs.", align="C")
    pdf.ln(25)

    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(0, 7, "github.com/openclaw042375-OpenClaw/OpenClaw_MemoryFix", align="C")

    # Content pages
    pdf.add_page()
    parse_and_render(pdf, README_PATH)

    pdf.output(OUTPUT_PATH)
    print(f"PDF generated: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
