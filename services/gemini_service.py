"""Grounded Gemini narratives with deterministic local fallback."""
import json
from config.settings import GEMINI_API_KEY, GEMINI_MODEL

_LAST_GEMINI_ERROR=None

def gemini_status():
    return {"configured":bool(GEMINI_API_KEY),"model":GEMINI_MODEL,"error":_LAST_GEMINI_ERROR}

def _json_default(value):
    if hasattr(value,"item"):return value.item()
    if hasattr(value,"isoformat"):return value.isoformat()
    return str(value)

def _dump(value):return json.dumps(value,default=_json_default,ensure_ascii=False)

def fallback_verdict(context):
    reasons=context.get("top_reasons",{})
    top=max(reasons,key=reasons.get) if reasons else "Not enough categorized return records"
    return (f"Evidence: {context.get('customer_return_rate',0):.1%} customer-initiated return rate among delivered orders; "
            f"{context.get('rto_rate',0):.1%} RTO rate; estimated recorded return handling cost ₹{context.get('return_cost_inr',0):,.0f}. "
            f"The most frequent recorded reason is {top}.\n\nHypothesis: unclear product expectations may contribute, but these synthetic associations do not prove causation.\n\n"
            "Recommended actions: audit the highest-volume reason against support tickets, clarify the relevant PDP/listing information, and track mature cohorts after changes.\n\n"
            "Limitations: all records are synthetic; recent outcomes can be incomplete; no incrementality or causal analysis is available.")

def _generate(prompt, response_schema=None):
    global _LAST_GEMINI_ERROR
    if not GEMINI_API_KEY:
        _LAST_GEMINI_ERROR="GEMINI_API_KEY is missing from the local .env or app secrets."
        return None
    try:
        from google import genai
        client=genai.Client(api_key=GEMINI_API_KEY)
        request={"model":GEMINI_MODEL,"input":prompt,"timeout":60}
        if response_schema:
            request["response_format"]={"type":"text","mime_type":"application/json","schema":response_schema}
        response=client.interactions.create(**request)
        text=response.output_text
        if not text:
            _LAST_GEMINI_ERROR="Gemini returned an empty response. Check model access and response safety settings."
            return None
        _LAST_GEMINI_ERROR=None
        return text
    except Exception as exc:
        message=str(exc).replace(GEMINI_API_KEY,"[redacted]").strip()
        _LAST_GEMINI_ERROR=f"{type(exc).__name__}: {message[:500]}"
        return None

def generate_business_verdict(context):
    schema={"type":"object","properties":{"evidence":{"type":"string"},"hypotheses":{"type":"array","items":{"type":"string"}},"recommendations":{"type":"array","items":{"type":"string"}},"limitations":{"type":"string"}},"required":["evidence","hypotheses","recommendations","limitations"]}
    raw=_generate("You are a cautious business analyst. Use only supplied metrics. Call these synthetic. Never imply causation. Context: "+_dump(context),schema)
    if raw:
        try:
            v=json.loads(raw)
            if not all(k in v for k in ("evidence","hypotheses","recommendations","limitations")):raise ValueError()
            return "**Evidence**\n"+v["evidence"]+"\n\n**Hypotheses**\n"+"\n".join("- "+x for x in v["hypotheses"])+"\n\n**Recommendations**\n"+"\n".join("- "+x for x in v["recommendations"])+"\n\n**Limitations**\n"+v["limitations"]
        except Exception:pass
    return fallback_verdict(context)

def generate_pattern_brief(pattern, context):
    evidence={"pattern":pattern,"related_context":context}
    schema={"type":"object","properties":{"pattern_summary":{"type":"string"},"evidence":{"type":"string"},"hypothesis":{"type":"string"},"actions":{"type":"array","items":{"type":"string"}},"limitations":{"type":"string"}},"required":["pattern_summary","evidence","hypothesis","actions","limitations"]}
    raw=_generate("You are a cautious returns analyst. Write a concise prevention pattern brief using only supplied aggregate evidence. Distinguish observation from hypothesis, avoid causal claims, and call synthetic records synthetic. Context: "+_dump(evidence),schema)
    if raw:
        try:
            v=json.loads(raw)
            required=("pattern_summary","evidence","hypothesis","actions","limitations")
            if not all(k in v for k in required):raise ValueError("incomplete response")
            return {"source":"Gemini AI","summary":v["pattern_summary"],"evidence":v["evidence"],"hypothesis":v["hypothesis"],"actions":v["actions"],"limitations":v["limitations"]}
        except Exception:pass
    rate=float(pattern.get("return_rate",0)); baseline=float(pattern.get("baseline_rate",0)); lift=float(pattern.get("lift_pp",0))
    dimension=pattern.get("dimension","segment"); segment=pattern.get("segment","unknown segment")
    return {"source":"Rule-based fallback (Gemini unavailable)","summary":f"Elevated customer returns in {dimension}: {segment}",
            "evidence":f"{pattern.get('returns',0)} customer returns among {pattern.get('orders',0)} delivered orders ({rate:.1%}), compared with a {baseline:.1%} filtered baseline ({lift:+.1f} percentage points).",
            "hypothesis":"This segment may have a product expectation or channel experience issue. The pattern is observational and does not establish cause.",
            "actions":[f"Review customer comments and linked support tickets for {segment}.","Check product page and campaign claims for mismatched specifications or imagery.","Track the same segment on mature delivered-order cohorts after any change."],
            "limitations":"All records are synthetic. Small or immature cohorts can produce unstable rates; this screen is a discovery signal, not a causal test."}

def answer_question(question,context,history=None):
    recent=(history or [])[-4:]
    prompt=("Answer the user using only the aggregated synthetic context. State evidence, distinguish hypotheses from facts, note limitations. "
            "Do not invent numbers or ask for personal data. Context: "+_dump(context)+"\nRecent conversation: "+_dump(recent)+"\nQuestion: "+question)
    result=_generate(prompt)
    return "**Gemini AI response**\n\n"+result.strip() if result else "**Rule-based fallback (Gemini unavailable)**\n\n"+fallback_answer(question,context)

def fallback_answer(question,context):
    q=question.lower()
    rates=context.get("channel_customer_return_rates",{})
    if any(word in q for word in ("channel","highest return")):
        if not rates:return "There are no delivered orders in the current filter, so I cannot compare channel return rates."
        name,metric=max(rates.items(),key=lambda item:item[1].get("rate",0))
        return (f"**Evidence:** {name} has the highest customer-initiated return rate in this filtered synthetic sample: "
                f"{metric['returns']}/{metric['orders']} delivered orders ({metric['rate']:.1%}). Rates are descriptive; differences do not establish why returns occur.")
    if any(word in q for word in ("complaint","complaints","support","customer feedback","reason")):
        issues=context.get("support_issue_counts",{}); reasons=context.get("top_reasons",{})
        return f"**Evidence:** common linked support themes: {issues or 'no linked ticket records'}. Customer return reason counts: {reasons or 'no categorized customer returns'}. These are synthetic counts, not a representative survey."
    if any(word in q for word in ("campaign","retained revenue","roas","marketing")):
        campaigns=context.get("campaigns",[])
        if not campaigns:return "No campaign records are available for the current filter, so campaign profitability cannot be compared."
        lines=[f"{x.get('campaign_name','Campaign')}: retained revenue ₹{float(x.get('retained_revenue',0)):,.0f}; retained ROAS {float(x.get('retained_roas',0)):.2f}x" for x in sorted(campaigns,key=lambda item:item.get("retained_roas",0))[:5]]
        return "**Lowest retained ROAS among the returned campaign records:**\n\n"+"\n".join("- "+line for line in lines)+"\n\nThis is synthetic campaign_id attribution, not causal lift."
    if any(word in q for word in ("margin","profitability","contribution")):
        return (f"Recorded return handling cost is ₹{context.get('return_cost_inr',0):,.0f}; the filtered customer-initiated return rate is "
                f"{context.get('customer_return_rate',0):.1%}. The available context does not include complete product variable costs and reliable ad spend allocation for a contribution-margin bridge, so it cannot quantify the margin decline.")
    if any(word in q for word in ("likely to return","most likely","predict","customer risk")):
        return "The demo does not train or validate an individual return-propensity model. I can describe aggregate product or channel patterns, but cannot reliably identify which specific customers will return."
    if any(word in q for word in ("commuter","product","sku")):
        candidates=[p for p in context.get("product_customer_return_rates",[]) if any(term in str(p.get("segment","")).lower() for term in q.split() if len(term)>3)]
        product_context=candidates or context.get("product_customer_return_rates",[])[:3]
        return (f"**Evidence:** filtered customer return rate is {context.get('customer_return_rate',0):.1%}. Product segments with elevated rates (delivered orders only): "
                f"{product_context or 'no segment met the minimum sample size'}. Reasons by product: {context.get('return_reasons_by_product',{})}. These associations are investigation leads, not proven causes.")
    reasons=context.get("top_reasons",{})
    return (f"The filtered sample has {context.get('orders',0):,} orders, a {context.get('customer_return_rate',0):.1%} customer-initiated return rate, "
            f"a {context.get('rto_rate',0):.1%} RTO rate, and ₹{context.get('return_cost_inr',0):,.0f} recorded return handling cost. "
            f"Most common customer return reasons: {reasons or 'none recorded'}. Ask about a channel, product, campaign, support theme, or margin data gap for a focused view.")
