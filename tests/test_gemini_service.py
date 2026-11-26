from services.gemini_service import fallback_verdict,generate_pattern_brief,answer_question
import services.gemini_service as service

def test_fallback_is_grounded_and_explains_limitations():
    text=fallback_verdict({"customer_return_rate":.2,"rto_rate":.1,"return_cost_inr":100,"top_reasons":{"Fit":5}})
    assert "20.0%" in text and "synthetic" in text and "Fit" in text

def test_pattern_brief_falls_back_to_observed_numbers(monkeypatch):
    monkeypatch.setattr(service,"_generate",lambda *args,**kwargs:None)
    brief=generate_pattern_brief({"dimension":"sku","segment":"SKU1","orders":20,"returns":5,"return_rate":.25,"baseline_rate":.15,"lift_pp":10},{})
    assert brief["source"].startswith("Rule-based") and "25.0%" in brief["evidence"] and brief["actions"]

def test_chat_fallback_answers_channel_question_and_serializes_aggregates(monkeypatch):
    monkeypatch.setattr(service,"_generate",lambda *args,**kwargs:None)
    context={"orders":10,"channel_customer_return_rates":{"Website":{"orders":8,"returns":2,"rate":.25}},"campaigns":[]}
    answer=answer_question("Which channel has the highest return rate?",context)
    assert "Website" in answer and "25.0%" in answer
