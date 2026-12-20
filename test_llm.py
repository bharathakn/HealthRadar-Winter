from backend.llm_engine import get_ai_recommendation
from backend.data_loader import prepare_outbreak_summary

if __name__ == "__main__":
    outbreak_data = prepare_outbreak_summary("KR Puram", "Dengue")
    print(get_ai_recommendation(outbreak_data))
