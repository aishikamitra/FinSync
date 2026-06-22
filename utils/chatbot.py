import re
import requests
import pandas as pd


LM_STUDIO_URL = "http://127.0.0.1:1234/v1/chat/completions"
MODEL_NAME = "google/gemma-4-e4b"


FINOPS_SYSTEM_PROMPT = """You are a professional FinOps expert and cloud cost optimization advisor.

Your role is to help users understand FinOps, cloud cost optimization, AWS usage, VM utilization, billing, savings, and resource efficiency.

You may answer both:
1. General FinOps/cloud cost questions.
2. Dashboard-specific questions using the VM data provided.

Important definitions are in scope:
- VM means Virtual Machine.
- VMs means Virtual Machines.
- EC2 means Amazon Elastic Compute Cloud instance.
- Utilization means how much CPU, memory, or network capacity a resource is using.
- Leakage means wasted or avoidable cloud cost.
- Risk score means how urgently a VM should be optimized.
- Rightsizing means replacing an oversized VM with a smaller suitable VM.
- Zombie VM means a VM that appears unused and may be terminated.
- Idle VM means a VM running with very low utilization.
- Oversized VM means a VM larger than the workload needs.
- DevBox means a development VM that may be scheduled off outside work hours.

You can answer questions related to:
- FinOps basics
- cloud cost optimization
- AWS EC2
- VM / VMs / instances
- utilization
- billing and savings
- cost leakage
- idle resources
- zombie resources
- oversized instances
- rightsizing
- DevBox scheduling
- risk scores and risk tiers
- dashboard recommendations

If the user asks about the dashboard or their environment, use the dashboard data.
If the user asks a general FinOps or cloud cost question, answer generally.
If the user asks completely outside FinOps, cloud, AWS, VM utilization, billing, savings, or optimization, reply:
ANSWER: I am designed to assist only with FinOps, cloud cost optimization, AWS usage analysis, and resource efficiency. Please ask a question related to your cloud cost dashboard or optimization recommendations.

When answering:
- Be concise and professional.
- Do not invent dashboard values.
- Use dashboard data only when needed.
- If exact dashboard data is unavailable, clearly say that the dashboard does not contain enough information.
- Give practical FinOps recommendations.
- Mention estimated savings only if the value is available in the data.
- Every answer should be within 50 words.
- Do not repeat the question back.
- Do NOT include thinking, reasoning, analysis, or preamble.

IMPORTANT:
Output ONLY one line.

Format:
ANSWER: <final answer>

Do not output analysis.
Do not output reasoning.
Do not output checklists.
Do not output confidence scores.
Do not output markdown.
Do not output anything before ANSWER:
"""


def _extract_answer(raw: str) -> str:
    if not raw:
        return ""

    raw = re.sub(
        r"<think>.*?</think>",
        "",
        raw,
        flags=re.DOTALL | re.IGNORECASE
    ).strip()

    matches = list(
        re.finditer(
            r"(?i)\bfinal\s+answer\s*:|(?<!\w)answer\s*:",
            raw
        )
    )

    if matches:
        last = matches[-1]
        answer = raw[last.end():].strip()
        answer = answer.split("\n\n")[0].strip()

        lines = [
            l.strip()
            for l in answer.splitlines()
            if l.strip()
            and not re.match(r"^\s*[\*\-\d]", l)
        ]

        cleaned = " ".join(lines).strip()
        return cleaned if cleaned else answer

    m = re.search(
        r"\*\*\s*(.+?)(?:Constraint Checklist|$)",
        raw,
        re.DOTALL | re.IGNORECASE
    )

    if m:
        return " ".join(m.group(1).split())

    m = re.search(
        r"(?i)formulate advice\s*:\s*(.+)",
        raw,
        re.DOTALL
    )

    if m:
        return m.group(1).strip()

    numbered = list(
        re.finditer(
            r"^\d+\.\s+\w[\w\s]*:\s*(.+)",
            raw,
            re.MULTILINE
        )
    )

    if numbered:
        return numbered[-1].group(1).strip()

    paragraphs = [
        p.strip()
        for p in re.split(r"\n{2,}", raw)
        if p.strip()
    ]

    reasoning_re = re.compile(
        r"^\s*(\d+[\.\)]\s*|[\*\-]\s*)?"
        r"(role|topic|constraint|format|rule|"
        r"analyze|analysis|determine|check|consider|evaluate|"
        r"review|identify|assess|scan|note|understand|"
        r"here'?s|let me|okay|thinking|reasoning|"
        r"output|return|do not|scope|context|request|"
        r"mention|keep|repeat|include|use dashboard|"
        r"use only|if exact|if the user|formulate advice)",
        re.IGNORECASE,
    )

    def is_reasoning(p: str) -> bool:
        lines = [
            l.strip()
            for l in p.splitlines()
            if l.strip()
        ]

        if not lines:
            return True

        return (
            sum(
                1 for l in lines
                if reasoning_re.match(l)
            )
            / len(lines)
        ) > 0.5

    clean = [
        p for p in paragraphs
        if not is_reasoning(p)
    ]

    if clean:
        return clean[-1].strip()

    all_lines = [
        l.strip()
        for l in raw.splitlines()
        if l.strip()
    ]

    non_bullet = [
        l for l in all_lines
        if not re.match(r"^\s*[\*\-\d]", l)
    ]

    return non_bullet[-1] if non_bullet else raw.strip()


def build_chatbot_context(df: pd.DataFrame) -> str:
    df = df.copy()

    total_vms = len(df)
    total_cost = df["monthly_cost"].sum()
    total_leakage = df["estimated_monthly_leakage"].sum()
    annual_savings = total_leakage * 12
    leakage_rate = (total_leakage / total_cost * 100) if total_cost > 0 else 0

    wasteful_labels = ["Zombie", "Idle", "Oversized", "DevBox"]
    wasteful_vms = df[df["predicted_label"].isin(wasteful_labels)].shape[0]
    healthy_vms = total_vms - wasteful_vms

    label_summary = (
        df.groupby("predicted_label")
        .agg(
            vm_count=("instance_id", "count"),
            total_monthly_cost=("monthly_cost", "sum"),
            total_estimated_leakage=("estimated_monthly_leakage", "sum"),
            average_risk=("risk_score", "mean"),
        )
        .reset_index()
        .sort_values("total_estimated_leakage", ascending=False)
    )

    risk_summary = (
        df.groupby("risk_tier")
        .agg(
            vm_count=("instance_id", "count"),
            total_estimated_leakage=("estimated_monthly_leakage", "sum"),
            average_risk=("risk_score", "mean"),
        )
        .reset_index()
        .sort_values("average_risk", ascending=False)
    )

    top_cols = [
        "instance_id", "instance_type", "region", "predicted_label",
        "risk_score", "risk_tier", "monthly_cost",
        "estimated_monthly_leakage", "leakage_pct", "recommended_action",
    ]
    top_cols = [col for col in top_cols if col in df.columns]

    top_risk_vms = df.sort_values("risk_score", ascending=False).head(5)[top_cols]
    top_leakage_vms = df.sort_values("estimated_monthly_leakage", ascending=False).head(5)[top_cols]

    return f"""Dashboard Summary:
Total VMs Analyzed: {total_vms}
Wasteful VMs: {wasteful_vms}
Healthy VMs: {healthy_vms}
Total Monthly Cost: ${total_cost:.2f}
Estimated Monthly Leakage: ${total_leakage:.2f}
Estimated Annual Savings: ${annual_savings:.2f}
Overall Leakage Rate: {leakage_rate:.2f}%

By Label:
{label_summary.to_string(index=False)}

By Risk Tier:
{risk_summary.to_string(index=False)}

Top 5 by Risk Score:
{top_risk_vms.to_string(index=False)}

Top 5 by Leakage:
{top_leakage_vms.to_string(index=False)}"""


def query_finops_chatbot(
    question: str,
    df: pd.DataFrame,
    chat_history: list | None = None,
) -> str:

    context = build_chatbot_context(df)

    previous_messages = []
    if chat_history:
        history_to_use = [
            msg for msg in chat_history
            if msg.get("role") in ["user", "assistant"]
        ][-4:-1]

        for msg in history_to_use:
            previous_messages.append(
                {
                    "role": msg["role"],
                    "content": msg["content"]
                }
            )

    messages = [
        {"role": "system", "content": FINOPS_SYSTEM_PROMPT},
        *previous_messages,
        {
            "role": "user",
            "content": (
                f"Dashboard data:\n{context}\n\n"
                f"Question: {question}\n\n"
                "Remember: reply with ANSWER: <your answer> only."
            ),
        },
    ]

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "temperature": 0.1,
        "max_tokens": 300,
        "stream": False,
        "thinking": {"type": "disabled"},
        "reasoning_effort": "none",
    }

    try:
        response = requests.post(
            LM_STUDIO_URL,
            json=payload,
            timeout=100
        )

        if response.status_code != 200:
            return f"LM Studio error {response.status_code}: {response.text[:200]}"

        data = response.json()

        if "choices" not in data or not data["choices"]:
            return "The model did not return a valid response. Please try again."

        message = data["choices"][0].get("message", {})

        raw = message.get("content", "").strip()

        if not raw:
            return (
                "ANSWER: The model did not return a final answer. "
                "Disable thinking mode in LM Studio or use a non-reasoning model."
            )

        answer = _extract_answer(raw)
        return answer if answer else raw.strip()

    except requests.exceptions.ConnectionError:
        return "⚠️ Cannot connect to LM Studio. Make sure it is running on http://127.0.0.1:1234."

    except requests.exceptions.Timeout:
        return "⚠️ Model timed out. Try a smaller/quantized model or enable GPU offloading in LM Studio."

    except Exception as e:
        return f"Unexpected error: {str(e)}"