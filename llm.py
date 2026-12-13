"""Yhteys paikalliseen LM Studio -palvelimeen (OpenAI-yhteensopiva)."""
import os

from openai import OpenAI

# Oletuksena kaikki pysyy omalla koneella. Saman rajapinnan toinen palvelin tai
# malli vaihdetaan ympäristömuuttujilla, koodia ei tarvitse muuttaa.
URL = os.environ.get("LLM_URL", "http://localhost:1234/v1")
MODEL = os.environ.get("LLM_MODEL", "qwen/qwen3.5-9b")

# Suuntasanat sidotaan akseleihin. Ilman tätä malli sekoitti etumerkkejä suomeksi.
AXES = ("Units are metres. The robot base is the origin. "
        "Axes: in front of the robot (Finnish: edessä, eteen) is +x, "
        "behind (takana, taakse) is -x, left (vasemmalla, vasemmalle) is +y, "
        "right (oikealla, oikealle) is -y, up is +z.")

# LM Studio ei vaadi avainta, mutta kirjasto vaatii jonkin arvon.
client = OpenAI(base_url=URL, api_key=os.environ.get("LLM_API_KEY", "lm-studio"), timeout=120)


def ask_json(system, user, schema_model):
    """Kysy mallilta vastaus, joka noudattaa annetun Pydantic-luokan rakennetta."""
    r = client.chat.completions.create(
        model=MODEL,
        temperature=0,                # sama kysymys -> mahdollisimman sama vastaus
        max_tokens=700,
        reasoning_effort="none",      # päättely päällä tokenit loppuivat ennen vastausta
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
        # LM Studio pakottaa vastauksen tähän JSON-rakenteeseen.
        response_format={"type": "json_schema", "json_schema": {
            "name": schema_model.__name__, "strict": True,
            "schema": schema_model.model_json_schema()}},
    )
    # Rakenne tarkistetaan vielä itse: malliin ei luoteta sokeasti.
    return schema_model.model_validate_json(r.choices[0].message.content)
