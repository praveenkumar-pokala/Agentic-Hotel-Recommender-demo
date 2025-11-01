# Agentic AI Hotel Personalization Demo

This repo is a teaching-quality, presentation-ready demo of how to build a personalized hotel recommendation system using Agentic AI principles. It is designed so you can explain it to business leaders, engineering teams, and AI architects in one flow.

---

## 1. Human Thought Process (How a real expert recommends a hotel)

When a good human travel concierge chooses a hotel for you, they are not running a blind search. They are thinking in layers:

### 1.1 Who are you right now?
- Are you traveling for business, family vacation, solo reset, honeymoon, layover?
- Do you care more about convenience, silence, romance, kid safety, or nightlife?  
- Do you need productivity (WiFi, desk, airport shuttle, early breakfast) or recovery (spa, view, low-noise)?

This matters because “best hotel” is completely different for:
- A parent with a 5-year-old
- Someone doing back-to-back customer demos at 8am
- A couple celebrating an anniversary

### 1.2 What is non-negotiable?
These are hard constraints. If they are missing, the hotel is rejected immediately.
Examples:
- Must have breakfast included (early 7am breakfast for morning meetings)
- Must have gym (to keep routine stable on long work travel)
- Must have airport shuttle if landing at 1am
- Must be kid-safe with shallow pool and play area

This is how experienced humans operate: they don't waste time negotiating on must-haves. They just filter.

### 1.3 What is comfortable spend per night?
Humans don’t just ask “cheapest”. They ask “what feels reasonable for you, *for this trip*?”  
Example: You are ok with ₹5.5K/night for Hyderabad on a business trip because you value walk-to-office convenience more than saving ₹700.

This is extremely important in enterprise travel because finance policy, psychology, and comfort all meet here.

### 1.4 What trade-offs are acceptable?
This is where judgment comes in:
- “This one is ₹600 higher but you can walk to Hitech City offices instead of taking a cab at 7am.”
- “This one is cheaper but noisy because it’s next to night clubs.”
- “This one is romantic and quiet but 9 km outside the city, so commuting will hurt.”

The human is doing *multi-objective optimization with context*.  
It’s not ranking. It’s reasoning.

### 1.5 Final output to the traveler
A human doesn’t just drop a list. They narrate the decision:
- “Take MetroLink Executive Suites. It’s 1 km from your meetings, breakfast is included, gym is decent, WiFi is reliable. Second option is AeroLink Transit Inn if you care more about airport proximity than daily meetings.”

That narration is actually gold.  
It builds **trust**.  
It gives **traceability** (“why this?”).  
It shows **alignment with your intent**.

This is what executives mean when they say “I want AI that thinks like a smart assistant, not a search engine.”


---

## 2. Orchestrating that human process as an Agentic Workflow

We now turn each mental step above into an *agent role* and wire them in sequence. The result is an auditable, extensible hotel recommendation engine.

### 2.1 Agents in this demo

1. PreferenceExtractorAgent  
   - Input: messy user intent ("I have meetings in Hitech City, want breakfast included, don't want noisy kids clubs")  
   - Output: clean structured constraints  
     ```python
     {
       "city": "Hyderabad",
       "budget_range": (4500, 6000),
       "must_haves": ["wifi", "breakfast", "gym"],
       "blacklist": ["kids_club"],
       "trip_type": "business"
     }
     ```
   - Why this matters: You cannot optimize unless you have structure.

2. CandidateRetrieverAgent  
   - Filters the hotel database using hard constraints  
   - City must match, budget must match, all must-have amenities must be present  
   - Also removes hotels that violate known dislikes

   This is exactly how humans say "no point even discussing this one".

3. ScoringAgent  
   - Ranks the filtered hotels using *transparent math*, not a black box
   - Higher weight to rating, decent weight to price, some weight to distance to the area you care about
   - Produces a reproducible `final_score` to support audit and governance

   This step answers Finance and Compliance when they ask "Why did you pick this hotel for an employee at this cost?"  
   You can literally show the formula.

4. CriticAgent (Self-Reflection / Safety Layer)  
   - Reads the top result and asks:  
     "Does this really make sense for this traveler and this trip type, or did we overfit on rating?"  
   - Generates a justification paragraph
   - This is an internal QA step that prevents dumb recommendations from reaching the end user

   This is where "agentic" starts to separate from "LLM answer". The system critiques itself.

5. ExplanationAgent  
   - Generates the final message to the user
   - Combines reasoning + tradeoffs + ranked shortlist

   This is where trust is built. This is what you would screenshot to leadership.

### 2.2 Orchestrator (the Agentic Brain / Conductor)

The `HotelRecommenderOrchestrator` glues all these agents in a loop:

1. Extract preferences  
2. Retrieve feasible hotels  
3. Score and rank  
4. Critique the top choice  
5. Explain to the human

In code (simplified):

```python
orchestrator = HotelRecommenderOrchestrator()
result = orchestrator.recommend(hotels_df, user_profile)

print(result["message"])
```

The orchestrator is the **planner and coordinator**.  
It is NOT just a function call.  
It is the place where you can insert new policies later without rewriting everything else. For example:
- "Reject hotels > 7km from meeting location for short trips"
- "Flag any hotel that breaks corporate nightly rate cap"
- "Ask for manager approval if spa + luxury theme is chosen on a business trip"

This is how you scale responsible AI in enterprises:  
you turn thought process → explicit agents → governed orchestration.

### 2.3 Why this matters to business leaders

- You can explain and audit the decision.
- You can enforce policy without killing employee comfort.
- You can plug in different 'brains' per trip type (family, executive visit, client meeting, emergency travel).
- You can log every decision step for compliance and reimbursement approval.
- You can A/B test the ScoringAgent math and prove ROI to finance.

### 2.4 Where to go next

- Swap the mock CSV with live hotel inventory from your provider of choice.
- Add a "PolicyAgent" that enforces corporate travel caps and escalates exception requests.
- Add memory so the agent remembers: "User hates breakfast that starts after 8am."
- Wrap this in LangGraph / MCP so each agent becomes a tool-driven node with traceable state transitions.
- Deploy behind chat, mobile app, or internal travel portal.

This is not a chatbot.  
This is a controlled decision engine that *thinks like a human and documents the thinking*.
