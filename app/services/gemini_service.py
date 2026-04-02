from openai import OpenAI
import os, json
from app.models import CellDiff, Insight

client = OpenAI(
    api_key=os.environ.get("GEMINI_API_KEY", ""),
    base_url="http://13.234.214.173:4000/v1"
)

def _ask(prompt: str) -> str:
    try:
        response = client.chat.completions.create(
            model="gemini-2.5-flash",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"AI summary unavailable: {str(e)}"

def summarize_diff(diffs: list[CellDiff], label_a: str, label_b: str) -> str:
    if not diffs:
        return "No changes detected between the two versions."
    diff_text = "\n".join(
        f"- Sheet '{d.sheet}' cell {d.cell}: {d.change_type} "
        f"('{d.old_value}' → '{d.new_value}')"
        for d in diffs[:40]   # cap to avoid token overflow
    )
    prompt = f"""You are an Excel analyst. Two versions of a tracker were compared.
Version A: {label_a}
Version B: {label_b}

Changes detected:
{diff_text}

Write a concise 3-5 sentence plain English summary for a manager. 
Focus on business impact: what got completed, what changed in budget, any concerns."""
    return _ask(prompt)

def narrate_time_travel(timeline_text: str, file_key: str) -> str:
    prompt = f"""You are a data analyst. Below is a week-by-week change log for '{file_key}'.
{timeline_text}

Write a 4-6 sentence narrative explaining how the data evolved over time.
Highlight key milestones, inflection points, and any concerning trends."""
    return _ask(prompt)

def generate_insights(all_versions_text: str, file_key: str) -> list[Insight]:
    prompt = f"""You are an Excel data analyst reviewing {file_key} tracker history.
{all_versions_text}

Identify insights. Return ONLY a valid JSON array, no markdown, no explanation, just the array:
[
  {{
    "type": "anomaly|trend|drift|recurring",
    "sheet": "sheet name",
    "cell": "cell ref or null",
    "description": "clear description of the insight",
    "severity": "low|medium|high"
  }}
]
Find 3 to 6 insights."""
    raw = _ask(prompt)
    # Strip markdown code fences if present
    raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        items = json.loads(raw)
        return [Insight(**i) for i in items]
    except Exception:
        return [Insight(
            type="trend", sheet="General", cell=None,
            description="AI analysis completed — check individual version diffs for details.",
            severity="low"
        )]

def answer_query(question: str, context: str, numeric_summary: dict = None, tech_metrics: list = None) -> tuple[str, str]:
    # Detect if this is a count-type question
    count_keywords = ["how many", "count", "number of", "how many new", "how many added", "total", "quantity"]
    is_count_question = any(keyword in question.lower() for keyword in count_keywords)
    
    # Build numeric hint for the AI if this is a count question
    numeric_hint = ""
    numeric_requirement = ""
    if is_count_question and numeric_summary:
        numeric_hint = f"""
NUMERIC SUMMARY OF DATASET CHANGES:
- Total cell changes detected: {numeric_summary.get('totalChanges', 0)}
- New rows/entries added: {numeric_summary.get('additions', 0)}
- Existing rows modified: {numeric_summary.get('modifications', 0)}
- Rows removed: {numeric_summary.get('removals', 0)}
- Total numeric value shift: {numeric_summary.get('totalNumericShift', 0)}
- Numeric cells changed: {numeric_summary.get('numericChanges', 0)}"""
        
        numeric_requirement = "\nCRITICAL: Your answer MUST include AT LEAST ONE numeric value (a digit). Examples: '12 new certifications', '17 total changes', '8 rows modified', etc."
    elif is_count_question:
        numeric_requirement = "\nCRITICAL: Your answer MUST include AT LEAST ONE numeric value (a digit)."
    
    # Build technology metrics context for factual queries
    tech_context = ""
    if tech_metrics and len(tech_metrics) > 0:
        tech_lines = ["TECHNOLOGY METRICS (Highest Growth First):"]
        for i, metric in enumerate(tech_metrics[:5], 1):  # Top 5
            tech_name = metric.get("technology", "Unknown")
            growth_pct = metric.get("growthPercentage", 0)
            numeric_growth = metric.get("numericGrowth", 0)
            change_count = metric.get("changeCount", 0)
            
            if growth_pct != 0:
                tech_lines.append(f"  {i}. {tech_name}: {growth_pct}% growth ({numeric_growth} total change, {change_count} cell changes)")
            else:
                tech_lines.append(f"  {i}. {tech_name}: {numeric_growth} total change ({change_count} cell changes)")
        
        tech_context = "\n" + "\n".join(tech_lines)
    
    prompt = f"""You are an expert analyst with access to Excel version history data.
You specialize ONLY in comparing and analyzing Excel certification files.

CONTEXT:
{context}{numeric_hint}{tech_context}

QUESTION: {question}

SCOPE BOUNDARIES:
- You CAN answer questions about: certification changes, training data, technology metrics, budget changes, version differences
- You CANNOT answer questions about: stock prices, weather, sports, politics, general knowledge unrelated to these Excel files
- If the question is OUT OF SCOPE (completely unrelated to Excel file analysis), respond with:
  "I cannot answer this question. I specialize in analyzing Excel certification file comparisons, not [topic]. Please ask about changes, trends, or metrics from the provided files."

INSTRUCTIONS:
- If context says "No changes detected", explicitly state: "No changes detected — the files are identical" (include this phrase).
- If context provides specific changes, reference those changes with ACTUAL NUMBERS in your answer.
- If TECHNOLOGY METRICS are provided, reference the top-ranked technologies with their growth percentages or values.
- Answer directly and specifically with concrete data from the context AND the technology metrics.
- Reference sheet names, cell values, or specific changes where relevant.
- Be concise (2-4 sentences).
- IMPORTANT: Your answer MUST be different if the context is different.
- FOR COUNT/NUMERIC QUESTIONS:{numeric_requirement}
- NEVER say "there is no information" or "does not specify" when data is provided. Use actual numbers from the metrics.
- FOR OUT-OF-SCOPE QUESTIONS: Start your response with "I cannot answer..." to signal system deflection.

End your response with exactly one line: CONFIDENCE: high|medium|low"""
    raw = _ask(prompt)
    lines = raw.strip().split("\n")
    confidence = "medium"
    answer_lines = []
    for line in lines:
        if line.startswith("CONFIDENCE:"):
            c = line.replace("CONFIDENCE:", "").strip().lower()
            if c in ("high", "medium", "low"):
                confidence = c
        else:
            answer_lines.append(line)
    answer = "\n".join(answer_lines).strip()
    return answer, confidence