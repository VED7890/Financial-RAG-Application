import re
from dataclasses import dataclass, field
from typing import Optional


COMPANY_ALIASES = {
    "amazon": ["amazon", "amzn", "amazon.com"],
    "apple": ["apple", "aapl", "apple inc"],
    "google": ["google", "alphabet", "goog", "googl"],
    "microsoft": ["microsoft", "msft"],
    "meta": ["meta", "facebook", "fb"],
    "tesla": ["tesla", "tsla"],
    "nvidia": ["nvidia", "nvda"],
}

FILING_TYPE_ALIASES = {
    "10-k": ["10-k", "10k", "annual report", "annual filing"],
    "10-q": ["10-q", "10q", "quarterly report", "quarterly filing"],
    "8-k": ["8-k", "8k", "current report"],
}


@dataclass
class AnalyzedQuery:
    """Result of query analysis with extracted metadata filters."""
    original_query: str
    companies: list = field(default_factory=list)
    years: list = field(default_factory=list)
    filing_types: list = field(default_factory=list)
    quarters: list = field(default_factory=list)
    is_comparison: bool = False

    def get_single_filter(self) -> Optional[dict]:
        """Build a ChromaDB-compatible metadata filter from extracted fields."""
        conditions = []

        if self.companies:
            if len(self.companies) == 1:
                conditions.append({"company": self.companies[0]})
            else:
                conditions.append({"company": {"$in": self.companies}})

        if self.years:
            if len(self.years) == 1:
                conditions.append({"year": self.years[0]})
            else:
                conditions.append({"year": {"$in": self.years}})

        if self.filing_types:
            if len(self.filing_types) == 1:
                conditions.append({"filing_type": self.filing_types[0]})
            else:
                conditions.append({"filing_type": {"$in": self.filing_types}})

        if not conditions:
            return None
        if len(conditions) == 1:
            return conditions[0]
        return {"$and": conditions}

    def get_company_filters(self) -> list:
        """Build per-company filters for comparison queries."""
        filters = []
        for company in self.companies:
            conditions = [{"company": company}]
            if self.years:
                conditions.append({"year": {"$in": self.years}} if len(self.years) > 1 else {"year": self.years[0]})
            if self.filing_types:
                conditions.append({"filing_type": self.filing_types[0]})
            filters.append({"$and": conditions} if len(conditions) > 1 else conditions[0])
        return filters


def analyze(query: str) -> AnalyzedQuery:
    """Analyze a query to extract companies, years, filing types, and comparison intent."""
    result = AnalyzedQuery(original_query=query)
    query_lower = query.lower()

    # Extract companies
    for canonical, aliases in COMPANY_ALIASES.items():
        for alias in aliases:
            if alias in query_lower:
                if canonical not in result.companies:
                    result.companies.append(canonical)
                break

    # Extract years
    year_matches = re.findall(r'\b(20[12]\d)\b', query)
    result.years = sorted(set(int(y) for y in year_matches))

    # Extract filing types
    for canonical, aliases in FILING_TYPE_ALIASES.items():
        for alias in aliases:
            if alias in query_lower:
                if canonical not in result.filing_types:
                    result.filing_types.append(canonical)
                break

    # Extract quarters
    quarter_matches = re.findall(r'\bq([1-4])\b', query_lower)
    result.quarters = sorted(set(f"Q{q}" for q in quarter_matches))

    # Detect comparison intent
    comparison_keywords = ["compare", "comparison", "versus", "vs", "difference", "differ", "against"]
    if len(result.companies) >= 2 or any(kw in query_lower for kw in comparison_keywords):
        result.is_comparison = True

    print(f"[QUERY] Analyzed: companies={result.companies}, years={result.years}, "
          f"filing_types={result.filing_types}, comparison={result.is_comparison}")

    return result
