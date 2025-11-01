"""
Agentic AI Hotel Recommender - Core Logic

This module contains simple "agent-like" components that we will orchestrate in the notebook.
We are intentionally keeping LLM calls mocked (no external API) so the entire demo is offline / runnable.
"""
import math
import pandas as pd

class UserProfile:
    """
    Represents the traveler. In production, this would be built from conversation memory,
    trip history, loyalty tier, etc.
    """
    def __init__(self, name, trip_type, city, budget_min, budget_max, must_haves,
                 nice_to_have, dislike, notes):
        self.name = name
        self.trip_type = trip_type  # "business", "family", "romantic", "solo_reset"
        self.city = city
        self.budget_min = budget_min
        self.budget_max = budget_max
        self.must_haves = must_haves
        self.nice_to_have = nice_to_have
        self.dislike = dislike
        self.notes = notes

class PreferenceExtractorAgent:
    """
    Pretend LLM agent that interprets the user request and converts it into structured filters.
    """
    def run(self, profile: UserProfile):
        return {
            "city": profile.city,
            "budget_range": (profile.budget_min, profile.budget_max),
            "must_haves": profile.must_haves,
            "blacklist": profile.dislike,
            "trip_type": profile.trip_type,
        }

class CandidateRetrieverAgent:
    """
    Filters hotels using hard constraints such as city, price range, must-have amenities.
    """
    def run(self, hotels_df: pd.DataFrame, pref):
        df = hotels_df.copy()

        # city filter
        df = df[df["city"].str.lower() == pref["city"].lower()]

        # budget filter
        lo, hi = pref["budget_range"]
        df = df[(df["base_price_per_night"] >= lo) & (df["base_price_per_night"] <= hi)]

        # must-have amenities filter
        def has_all_amenities(row):
            ams = set(a.strip().lower() for a in row["amenities"].split(","))
            for need in pref["must_haves"]:
                if need.lower() not in ams:
                    return False
            return True
        df = df[df.apply(has_all_amenities, axis=1)]

        # blacklist check (dislikes)
        def violates_blacklist(row):
            ams = set(a.strip().lower() for a in row["amenities"].split(","))
            for bad in pref["blacklist"]:
                if bad.lower() in ams:
                    return True
            return False
        df = df[~df.apply(violates_blacklist, axis=1)]

        return df.reset_index(drop=True)

class ScoringAgent:
    """
    Scores candidates. You can imagine this as 'reasoning + prioritization'.
    We reward:
    - good rating
    - lower price (cost awareness)
    - lower distance to center (convenience)
    """
    def __init__(self, w_rating=0.5, w_price=0.3, w_distance=0.2):
        self.w_rating = w_rating
        self.w_price = w_price
        self.w_distance = w_distance

    def normalize_column(self, series, invert=False):
        # min-max normalize to [0,1]. If invert=True: high original -> low normalized.
        mn = float(series.min())
        mx = float(series.max())
        # avoid div by zero
        if math.isclose(mx, mn):
            return pd.Series([1.0]*len(series), index=series.index)
        norm = (series - mn) / (mx - mn)
        return 1.0 - norm if invert else norm

    def run(self, df: pd.DataFrame):
        if df.empty:
            return df

        scored = df.copy()
        scored["score_rating"] = self.normalize_column(scored["rating"], invert=False)
        scored["score_price"]  = self.normalize_column(scored["base_price_per_night"], invert=True)
        scored["score_location"] = self.normalize_column(scored["distance_km_from_center"], invert=True)

        scored["final_score"] = (
            self.w_rating   * scored["score_rating"] +
            self.w_price    * scored["score_price"] +
            self.w_distance * scored["score_location"]
        )
        scored = scored.sort_values("final_score", ascending=False).reset_index(drop=True)
        return scored

class CriticAgent:
    """
    Looks at top results and generates a justification paragraph.
    In production this is an LLM "self-critic / reflection" stage.
    """
    def run(self, scored_df: pd.DataFrame, pref) -> str:
        if scored_df.empty:
            return "No hotels match your constraints. Try relaxing budget or must-have amenities."

        top = scored_df.iloc[0]
        bullets = []
        bullets.append(f"It fits your budget ({pref['budget_range'][0]}-{pref['budget_range'][1]} INR).")
        bullets.append(f"It is rated {top['rating']} / 5 which is high for this city segment.")
        bullets.append(f"It includes your must-haves: {', '.join(pref['must_haves'])}.")
        bullets.append(f"It is about {top['distance_km_from_center']} km from key area, so commute is manageable.")
        explanation = (
            f"{top['name']} is recommended first because:\n- " + "\n- ".join(bullets) +
            "\nWe think this balances comfort, cost, and convenience for your trip type."
        )
        return explanation

class ExplanationAgent:
    """
    Converts the justification + candidate table -> nice human-facing summary.
    """
    def run(self, scored_df: pd.DataFrame, critic_text: str, profile: UserProfile) -> str:
        lines = []
        lines.append(f"Hi {profile.name}, here are the best stays in {profile.city} for your {profile.trip_type} trip.")
        lines.append("Top pick reasoning:")
        lines.append(critic_text)
        lines.append("Shortlist (ranked):")
        for idx, row in scored_df.iterrows():
            lines.append(
                f"{idx+1}. {row['name']} @ ~₹{row['base_price_per_night']}/night, "
                f"rating {row['rating']}, vibe: {row['themes']}"
            )
        return "\n".join(lines)

class HotelRecommenderOrchestrator:
    """
    This class is the 'Agentic Workflow Orchestrator'.
    It wires multiple agents together into a thought-like loop:
      1. Extract preferences (understand user intent)
      2. Retrieve candidates
      3. Score and rank
      4. Critique / reflect
      5. Explain to user
    """
    def __init__(self):
        self.pref_agent = PreferenceExtractorAgent()
        self.retriever  = CandidateRetrieverAgent()
        self.scorer     = ScoringAgent()
        self.critic     = CriticAgent()
        self.explainer  = ExplanationAgent()

    def recommend(self, hotels_df: pd.DataFrame, profile: UserProfile):
        # 1. Understand user
        pref_struct = self.pref_agent.run(profile)

        # 2. Retrieve raw matches
        cands = self.retriever.run(hotels_df, pref_struct)

        # 3. Score
        ranked = self.scorer.run(cands)

        # 4. Critique / reflection
        critic_text = self.critic.run(ranked, pref_struct)

        # 5. Final explanation
        message = self.explainer.run(ranked, critic_text, profile)

        return {
            "pref_struct": pref_struct,
            "candidates": cands,
            "ranked": ranked,
            "critic_text": critic_text,
            "message": message
        }
