"""What ESMA's FIRDS register gives for the securities the tests use.

Read from registers.esma.europa.eu on 2026-12-22, so the tests hold the
importer to real classes, not invented ones. `cfi()` is the flags a run adds
after fetching the addresses the importer prints.
"""

CFI = {
    "US0378331005": "ESVUFR",  # Apple
    "US5949181045": "ESVUFR",  # Microsoft
    "US67066G1040": "ESVUFR",  # NVIDIA
    "US88160R1014": "ESVUFR",  # Tesla
    "DE0008404005": "ESVTFR",  # Allianz
    "DE0007164600": "ESVUFB",  # SAP
    "PLPKN0000018": "ESVUFB",  # Orlen
    "ES0144580Y14": "ESVUFB",  # Iberdrola
    "FR0000120271": "ESVUFN",  # TotalEnergies
    "BMG491BT1088": "ESVUFR",  # Invesco Ltd: the company, not its ETFs
    "US97717P1049": "ESVUFR",  # WisdomTree, Inc.
    "FR0004125920": "ESVUFN",  # Amundi SA
    "US7561091049": "CBMJXS",  # Realty Income: a REIT, a listed company
    "IE00BK5BQT80": "CEOGES",  # Vanguard FTSE All-World UCITS ETF
    "IE00BYPLS672": "CEOGES",  # L&G Cyber Security UCITS ETF
    "US9229083632": "CEOJMS",  # Vanguard S&P 500 ETF (VOO)
    "US92189F6768": "CEOJLS",  # VanEck Semiconductor ETF
    "IE00B4ND3602": "EYAYFT",  # iShares Physical Gold ETC
    "JE00B1VS3770": "DAZSPR",  # WisdomTree Physical Gold: an ETC filed as debt
}


def cfi() -> list[str]:
    return [a for isin, code in CFI.items() for a in ("--cfi", f"{isin}={code}")]
