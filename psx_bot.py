from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import datetime
from email.message import EmailMessage
import json
import os
import re
import smtplib
import ssl
import time
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup
import requests

# ================= SETTINGS =================
MAX_RANGE_POS_PCT = 10.0  # <= 10% of 52-week range (bottom ya bottom ke aas-paas)
MAX_WORKERS = 10          # ~480+ symbols ke liye balanced speed
REQUEST_DELAY = 0.25
TIMEZONE = ZoneInfo("Asia/Karachi")

# ================= GMAIL SMTP SETTINGS =================
GMAIL_SENDER = (
    os.getenv("SENDER_EMAIL")
    or os.getenv("GMAIL_SENDER")
    or ""
).strip()
GMAIL_APP_PASSWORD = (
    os.getenv("EMAIL_APP_PASSWORD")
    or os.getenv("GMAIL_APP_PASSWORD")
    or ""
).strip()
GMAIL_RECEIVER = (
    os.getenv("RECEIVER_EMAIL")
    or os.getenv("GMAIL_RECEIVER")
    or GMAIL_SENDER
).strip()
SEND_EMAIL_ON_EMPTY = True

COUNTER_FILE = "daily_scan_counter.json"

# ================= USER PSX SYMBOLS LIST (NC & DUPLICATES REMOVED) =================
PSX_SYMBOLS = [
    "PASL", "YOUW", "AGHA", "WTL", "LSECL", "SSGC", "KOSM", "CNERGY", "BOP", "ASL",
    "LSEFSL", "PIBTL", "FNEL", "AHCL", "TPLL", "PRL", "TELE", "PACE", "DCL", "KEL",
    "MLCF", "PTC", "TPLP", "TPLRF1", "SNGP", "TISL", "DFML", "CSIL", "GCIL", "WASL",
    "PIAHCLA", "ZALR", "TRG", "MDTL", "BECO", "NGLEL", "TSBL", "ZAL", "ORM", "CLCPS",
    "PAEL", "UNITY", "NCPL", "DGKC", "STPL", "FCCL", "TPL", "GATM", "TREET", "AICL",
    "DNCC", "CLVL", "WAVESAPP", "EFERT", "FFL", "NML", "DSL", "CHBL", "HUBC", "ASTL",
    "FDPL", "AMTEX", "CWHC", "JVDC", "ABHI", "BAFL", "LOADS", "HASCOL", "SEARL", "NRL",
    "ZUMA", "LOTCHEM", "NBP", "TOMCL", "SPSL", "BNL", "DSIL", "UVICR1", "FCSC", "SELECT",
    "THCCL", "PPL", "LUCK", "WAVES", "OGDC", "SLM", "CTM", "SYS", "OBOY", "CLOV",
    "TBL", "ENGROH", "TPLT", "BLUEX", "PSO", "LIVEN", "PREMA", "ITANZ", "MACFL", "KOHC",
    "ZTL", "RPL", "AKBL", "HBL", "FCL", "NPL", "SLGL", "STCL", "TGL", "PASM",
    "BAHL", "FFC", "GFIL", "MFL", "PAKRI", "TSPL", "NCL", "GGL", "KML", "KAPCO",
    "HWQS", "ANL", "PSX", "SZTM", "SPEL", "PGLC", "GSPM", "FABL", "TSMF", "MARI",
    "JSMFETF", "MZNPETF", "ITTEFAQ", "ATRL", "KTML", "ILP", "SAIF", "MEBL", "HUMNL", "FATIMA",
    "FANM", "TCORP", "AIRLINK", "QTECH", "MIIETF", "QUICE", "FEM", "FCEPL", "LSEVL", "OML",
    "BAPL", "DCR", "GHGL", "RUBY", "AVN", "POWER", "ARUJ", "TOWL", "STL", "GOC",
    "DWSM", "BML", "DBCI", "BIPL", "SSML", "AGP", "UBL", "FPRM", "FPJM", "IMAGE",
    "CJPL", "GGGL", "JSBL", "TRSM", "WAHDAT", "GWLC", "GCWL", "AGSML", "AKDSL", "BPL",
    "DFSM", "SPWL", "UNIC", "OCTOPUS", "ALTN", "GAL", "ARMG", "CEPB", "PAKQATAR", "LEUL",
    "FFLM", "MERIT", "FIBLM", "AMBL", "KOHE", "KOHTM", "SNBL", "KOIL", "CPHL", "MUGHAL",
    "NATF", "GATI", "ICCI", "HCAR", "GRR", "PICT", "CHCC", "IREIT", "PRWM", "BBFL",
    "SBL", "ASC", "SITC", "SHNI", "REDCO", "NRSL", "EPCL", "MTL", "SAZEW", "ADMM",
    "PIL", "MCB", "HTL", "ALAC", "SOYASUP", "NCML", "ISL", "HICL", "GUSM", "GHNI",
    "EPQL", "SGF", "UDLI", "PIOC", "MEHT", "PPVC", "IBLHL", "BFAGRO", "ANSM", "GDL",
    "INIL", "IPAK", "BERG", "SYM", "MSCL", "JSCL", "SIBL", "TATM", "SEL", "DLL",
    "786", "POL", "UVIC", "DOL", "KSBP", "NETSOL", "CPPL", "SPAC2", "CFL", "JATM",
    "SINDM", "FTSM", "FECM", "CSAP", "KOHP", "SHDT", "HINO", "RUPL", "GTYR", "ICL",
    "LPGL", "DAAG", "BGL", "MWMP", "SRVI", "ARCTM", "SERT", "FECTC", "GLAXO", "UCAPM",
    "HRPL", "BFBIO", "UBLPETF", "MIRKS", "BUXL", "PKGP", "DIIL", "DWAE", "SRR", "BELA",
    "EMCO", "AGL", "FTMM", "FLYNG", "IMS", "SURC", "FCIBL", "DEL", "BCL", "LCI",
    "ECOP", "PRET", "NICL", "HMB", "BIFO", "NNAR", "MRNS", "PNSC", "ASTM", "WAFI",
    "SNAI", "ADAMS", "POML", "HALEON", "ABL", "COLG", "NATM", "HBLTETF", "AGTL", "BFMOD",
    "PKGI", "IDRT", "BWCL", "BRRG", "EXIDE", "EFUG", "FEROZ", "FRSM", "UDPL", "CCM",
    "JGICL", "ESBL", "RICL", "FCEL", "ASHT", "PQGTL", "KSTM", "UBDL", "SKRS", "ASICR2",
    "ICIBL", "JSML", "GAMON", "CRTM", "ALIFE", "AGIL", "SMCPL", "QUET", "SLYT", "ATBA",
    "CHAS", "PAKL", "PPP", "CENI", "APL", "OLPM", "AHL", "ALNRS", "NONS", "OLPL",
    "SML", "FML", "ATIL", "PIM", "JLICL", "SHFA", "JSIL", "PTL", "MQTM", "FZCM",
    "STML", "AGIC", "MSOT", "DADX", "IDYM", "FHAM", "PSYL", "MACTER", "SARC", "TRIPF",
    "NSRM", "HAEL", "INDU", "OTSU", "IGIHL", "PAKD", "HINOON", "SEPL", "PAKT", "BWHL",
    "PINL", "SPL", "IGIL", "GRYL", "HGFA", "MFFL", "INKL", "GADT", "NITGETF", "ABOT",
    "NAGC", "NEXT", "SHEZ", "GVGL", "JAZZSURE", "SSOM", "ACPL", "JSGBETF", "HIFA", "WAHN",
    "SCBPL", "ANTM", "ATLH", "TSML", "PSEL", "EPCLPS", "BOK", "BAFS", "NBPGETF", "DWTM",
    "WU", "PECO", "PCAL", "ZAHID", "JUBS", "EFUL", "AKGL", "STJT", "PAKOXY", "IDEAL",
    "MUREB", "JDMT", "FRCL", "JKSM", "IML", "PMRS", "TICL", "ARPL", "ACIETF", "HABSM",
    "BHAT", "ELSM", "SANSM", "FSWL", "KHTC", "LPL", "DINT", "SUTM", "SUHJ", "DYNO",
    "THALL", "MCBIM", "KPUS", "ASLPS", "STYLERS", "PKGS", "KCL", "AATM", "BATA", "ARPAK",
    "JSGCL", "BNWM", "JSRR", "FIL", "PABC", "SHJS", "ANLNV", "HUSI", "FASM", "EWIC",
    "IBFL", "SHCM", "AABS", "AHTM", "ZIL", "NESTLE", "ASIC", "SFL", "ELCM", "JDWS",
    "RMPL", "SHSML", "DMC", "SAPT", "REWM", "BTL", "AKDHL", "MUGHALC", "HPL", "ASLCPS",
    "KHYT", "UPFL", "ISIL",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Referer": "https://dps.psx.com.pk/",
}


def get_now_pkt():
    return datetime.now(TIMEZONE)


def get_daily_run_number(now_dt):
    today_key = now_dt.strftime("%Y-%m-%d")
    count = 0

    if os.path.exists(COUNTER_FILE):
        try:
            with open(COUNTER_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("date") == today_key:
                count = int(data.get("count", 0))
        except Exception:
            count = 0

    run_no = count + 1
    with open(COUNTER_FILE, "w", encoding="utf-8") as f:
        json.dump({"date": today_key, "count": run_no}, f)

    return run_no


def build_base_filename(run_no, now_dt):
    """Format: {run_no}.DD.MM.YY.HH.MMAM_PM (e.g. 1.01.12.26.02.55PM)"""
    date_part = now_dt.strftime("%d.%m.%y")
    hour_12 = now_dt.strftime("%I")
    minute = now_dt.strftime("%M")
    ampm = now_dt.strftime("%p")
    return f"{run_no}.{date_part}.{hour_12}.{minute}{ampm}"


def extract_price(soup, text):
    for sel in [".quote__close", ".quote__price", "[class*='quote__close']"]:
        el = soup.select_one(sel)
        if el:
            m = re.search(
                r"(?:Rs\.?\s*)?([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)",
                el.get_text(" ", strip=True),
            )
            if m:
                val = float(m.group(1).replace(",", ""))
                if val > 0:
                    return val

    m_rs = re.search(r"\bRs\.?\s*([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)", text)
    if m_rs:
        val = float(m_rs.group(1).replace(",", ""))
        if val > 0:
            return val

    return None


def check_symbol(symbol):
    time.sleep(REQUEST_DELAY)
    try:
        r = requests.get(
            f"https://dps.psx.com.pk/company/{symbol}",
            headers=HEADERS,
            timeout=12,
        )
        if r.status_code != 200:
            return None

        soup = BeautifulSoup(r.text, "html.parser")
        text = soup.get_text(" ", strip=True)

        m_range = re.search(
            r"52[-\s]*WEEK\s*RANGE\s*\^?\s*([0-9,.]+)\s*[-–—]\s*([0-9,.]+)",
            text,
            re.IGNORECASE,
        )
        if not m_range:
            return None

        low_52w = float(m_range.group(1).replace(",", ""))
        high_52w = float(m_range.group(2).replace(",", ""))
        price = extract_price(soup, text)

        if price and high_52w > low_52w > 0:
            range_pos_pct = ((price - low_52w) / (high_52w - low_52w)) * 100.0
            above_low_pct = ((price - low_52w) / low_52w) * 100.0
            if range_pos_pct <= MAX_RANGE_POS_PCT:
                return (symbol, price, low_52w, high_52w, range_pos_pct, above_low_pct)
    except Exception:
        pass
    return None


def save_results(results, total_symbols, elapsed, base_name, now_dt):
    txt_path = f"{base_name}.txt"
    csv_path = f"{base_name}.csv"
    now_str = now_dt.strftime("%d-%m-%Y %I:%M:%S %p PKT")

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Rank", "Symbol", "Price", "52W_Low", "52W_High",
            "Range_Pos_Pct", "Above_Low_Pct"
        ])
        for idx, (sym, price, low_52w, high_52w, range_pos_pct, above_low_pct) in enumerate(results, start=1):
            writer.writerow([
                idx, sym, f"{price:.2f}", f"{low_52w:.2f}", f"{high_52w:.2f}",
                f"{range_pos_pct:.2f}", f"{above_low_pct:.2f}"
            ])

    lines = [
        f"PSX 52-Week Range Bottom <= {MAX_RANGE_POS_PCT}% Report ({now_str})",
        f"Report File: {base_name}",
        f"Total Symbols Scanned: {total_symbols} | Matches: {len(results)} | Time Taken: {elapsed:.1f}s",
        "=" * 98,
    ]
    for idx, (sym, price, low_52w, high_52w, range_pos_pct, above_low_pct) in enumerate(results, start=1):
        lines.append(
            f"{idx:>3}. {sym:<8} | Price: {price:>8.2f} | "
            f"52W Range: {low_52w:>7.2f} - {high_52w:>7.2f} | "
            f"Range Pos: {range_pos_pct:>5.2f}% | +{above_low_pct:.2f}% above low"
        )

    lines.extend([
        "=" * 98,
        "Matched Symbols:",
        ", ".join(r[0] for r in results) if results else "None",
    ])

    report_text = "\n".join(lines)
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    return txt_path, csv_path, report_text


def send_gmail_alert(results, report_text, txt_path, csv_path, base_name):
    if not results and not SEND_EMAIL_ON_EMPTY:
        print("No matching symbols; skipped sending email (SEND_EMAIL_ON_EMPTY=False).")
        return

    clean_pw = GMAIL_APP_PASSWORD.replace(" ", "").strip()
    if not GMAIL_SENDER or not GMAIL_RECEIVER or not clean_pw:
        print("Gmail secrets (SENDER_EMAIL / EMAIL_APP_PASSWORD / RECEIVER_EMAIL) set nahi hain.")
        return

    symbols_str = ", ".join(r[0] for r in results) if results else "None"
    msg = EmailMessage()
    msg["Subject"] = f"PSX <= {MAX_RANGE_POS_PCT}% Range Alert ({len(results)} found) | {base_name}"
    msg["From"] = GMAIL_SENDER
    msg["To"] = GMAIL_RECEIVER
    msg.set_content(
        f"Matched Symbols ({len(results)}): {symbols_str}\n\n"
        f"{report_text}"
    )

    for attachment_path in (csv_path, txt_path):
        if os.path.exists(attachment_path):
            with open(attachment_path, "rb") as f:
                file_data = f.read()
            msg.add_attachment(
                file_data,
                maintype="application",
                subtype="octet-stream",
                filename=os.path.basename(attachment_path),
            )

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=25) as server:
            server.login(GMAIL_SENDER, clean_pw)
            server.send_message(msg)
        print(f"Gmail alert sent to {GMAIL_RECEIVER}")
    except Exception as e:
        print(f"Gmail alert failed: {e}")


def main():
    start_t = time.time()
    now_dt = get_now_pkt()
    run_no = get_daily_run_number(now_dt)
    base_name = build_base_filename(run_no, now_dt)

    seen = set()
    symbols = []
    for raw in PSX_SYMBOLS:
        sym = raw.strip().upper()
        if sym and sym != "NC" and sym not in seen:
            seen.add(sym)
            symbols.append(sym)

    print(
        f"Scan #{run_no} | Scanning {len(symbols)} PSX symbols "
        f"(<= {MAX_RANGE_POS_PCT}% of 52-week range)..."
    )

    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {pool.submit(check_symbol, sym): sym for sym in symbols}
        for future in as_completed(futures):
            res = future.result()
            if res:
                results.append(res)

    results.sort(key=lambda x: x[4])
    elapsed = time.time() - start_t

    txt_path, csv_path, report_text = save_results(
        results, len(symbols), elapsed, base_name, now_dt
    )

    print(
        f"\n=== PSX BOTTOM <= {MAX_RANGE_POS_PCT}% OF 52W RANGE: "
        f"{len(results)}/{len(symbols)} SYMBOLS ({elapsed:.1f}s) ==="
    )
    for idx, (sym, price, low_52w, high_52w, range_pos_pct, above_low_pct) in enumerate(results, start=1):
        print(
            f"{idx:>3}. {sym:<8} | Price: {price:>8.2f} | "
            f"52W Range: {low_52w:>7.2f} - {high_52w:>7.2f} | "
            f"Range Pos: {range_pos_pct:>5.2f}% | +{above_low_pct:.2f}% above low"
        )

    print("\nSymbols Only:")
    print(", ".join(r[0] for r in results) if results else "None")
    print(f"\nSaved to: {txt_path} and {csv_path}")

    send_gmail_alert(results, report_text, txt_path, csv_path, base_name)


if __name__ == "__main__":
    main()
