import streamlit as st
from google import genai
from pydantic import BaseModel
import unicodedata

aliments = {
    "tomate": [], "champignon": [], "ail": [], "oignon": [],
    "pomme de terre": [], "carotte": [], "courgette": [],
    "poivron": [], "aubergine": [], "citron": [], "pomme": [],
    "banane": [], "riz": [], "lentilles": [], "pois chiches": [],
    "huile d'olive": [], "sel": ["sel ajouté"], "poivre": [],
    "eau": [], "sucre": ["sucre ajouté"], "persil": [],
    "miel": ["animal", "sucre ajouté"],
    "œuf": ["Œufs", "animal"], "lait": ["Lait", "animal"],
    "beurre": ["Lait", "animal"],
    "fromage": ["Lait", "animal", "présure inconnue"],
    "poulet": ["viande", "animal"], "bœuf": ["viande", "animal"],
    "porc": ["viande", "animal", "porc"],
    "saumon": ["Poissons", "animal", "viande"],
    "sardine": ["Poissons", "animal", "viande"],
    "crevette": ["Crustacés", "animal", "viande"],
    "farine de blé": ["Gluten"], "arachide": ["Arachides"],
    "amande": ["Fruits à coque"], "noix": ["Fruits à coque"],
    "tofu nature": ["Soja"], "sésame": ["Sésame"],
    "céleri": ["Céleri"], "graines de moutarde": ["Moutarde"],
    "lupin": ["Lupin"], "moule": ["Mollusques", "animal", "viande"]
}
allergenes = ["Gluten", "Crustacés", "Œufs", "Poissons", "Arachides",
              "Soja", "Lait", "Fruits à coque", "Céleri", "Moutarde",
              "Sésame", "Sulfites", "Lupin", "Mollusques"]

def normaliser(texte):
    texte = texte.lower().strip().replace("œ", "oe")
    return "".join(c for c in unicodedata.normalize("NFD", texte)
                   if not unicodedata.combining(c))

noms = {}
for nom in aliments:
    noms[normaliser(nom)] = nom
    noms[normaliser(nom) + "s"] = nom
noms["pommes de terre"] = "pomme de terre"
noms["patate"] = "pomme de terre"
noms["patates"] = "pomme de terre"
noms["oeufs"] = "œuf"

class Ingredient(BaseModel):
    nom: str
    quantite: str

class Alternative(BaseModel):
    remplacer: str
    par: str

class Recette(BaseModel):
    nom: str
    ingredients: list[Ingredient]
    temps: str
    etapes: list[str]
    alternatives: list[Alternative]

class Resultat(BaseModel):
    recettes: list[Recette]

st.set_page_config(page_title="My Cuisine")
st.title("🍳 My Cuisine")
st.write("Des recettes adaptées à vos ingrédients.")
st.caption("Entrez uniquement des noms d'aliments, sans données personnelles ou médicales.")
ingredients = st.text_area("Ingrédients disponibles, séparés par des virgules")
type_plat = st.radio("Type de plat", ["Salé", "Sucré"])
cuisine = st.selectbox("Cuisine", ["Marocaine", "Italienne", "Française", "Asiatique", "Autre"])
style = st.radio("Style", ["Traditionnel", "Moderne"])
personnes = st.number_input("Nombre de personnes", min_value=1, max_value=20, value=2)

sante = st.multiselect("État de santé (facultatif, conservé localement)",
    ["Cholestérol élevé", "Diabète", "Hypertension", "Maladie cœliaque",
     "Maladie rénale", "Troubles digestifs", "Autre"])
accord = True
if sante:
    st.warning("Les régimes médicaux ne sont pas encore validés. Suivez les recommandations de votre professionnel de santé.")
    accord = st.checkbox("Je souhaite uniquement des idées culinaires générales, non médicales.")

regimes = st.multiselect("Restrictions alimentaires",
    ["Végétarien", "Végétalien", "Sans porc", "Sans alcool",
     "Sans sucre ajouté", "Sans sel ajouté"])
allergies = st.multiselect("Allergies / intolérances à exclure", allergenes)
autres = st.text_input("Autres aliments à exclure (séparés par des virgules)")

if st.button("Trouver des recettes"):
    if not accord or not ingredients.strip():
        st.warning("Vérifiez vos choix et entrez vos ingrédients.")
        st.stop()
    interdits = set(allergies)
    if "Végétarien" in regimes:
        interdits.update(["viande", "présure inconnue"])
    if "Végétalien" in regimes:
        interdits.add("animal")
    if "Sans porc" in regimes:
        interdits.add("porc")
    if "Sans sucre ajouté" in regimes:
        interdits.add("sucre ajouté")
    if "Sans sel ajouté" in regimes:
        interdits.add("sel ajouté")

    exclus = set()
    for x in autres.split(","):
        if x.strip():
            nom = noms.get(normaliser(x))
            if not nom:
                st.error("Un aliment à exclure n'est pas reconnu. Aucune recette n'est proposée.")
                st.stop()
            exclus.add(nom)
            interdits.update(set(aliments[nom]).intersection(allergenes))

    autorises = {nom for nom, tags in aliments.items()
                 if nom not in exclus and not interdits.intersection(tags)}
    saisie = [x.strip().lower() for x in ingredients.split(",") if x.strip()]
    if not regimes and not allergies and not autres.strip():
        disponibles = [noms.get(normaliser(x), x) for x in saisie]
        autorises.update(disponibles)
    else:
        fournis = [noms.get(normaliser(x), "") for x in saisie]
        disponibles = [x for x in fournis if x in autorises]
        if len(disponibles) < len(saisie):
            st.warning("Des ingrédients incompatibles ou non vérifiés ont été écartés.")
    if not disponibles:
        st.error("Aucun ingrédient reconnu et compatible.")
        st.stop()

    prompt = f"""
    Propose 5 recettes différentes en français pour {personnes} personne(s).
    Type : {type_plat}. Cuisine : {cuisine}. Style : {style}.
    Ingrédients disponibles : {', '.join(disponibles)}.
    Utilise exclusivement les aliments suivants : {', '.join(sorted(autorises))}.
    Respecte leurs noms exacts. N'introduis aucun autre aliment dans les
    ingrédients, les étapes ou les alternatives. Indique les quantités,
    le temps de préparation et de cuisson, et les étapes.
    Ne donne aucun conseil médical.
    """
    try:
        client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
        with st.spinner("Création des recettes..."):
            reponse = client.interactions.create(
                model="gemini-3.5-flash-lite",
                input=prompt,
                response_format={"type": "text", "mime_type": "application/json",
                                 "schema": Resultat.model_json_schema()}
            )
            resultat = Resultat.model_validate_json(reponse.output_text)

        st.warning("Recettes générées par IA. Vérifiez les ingrédients, les étiquettes et la contamination croisée. Le filtre ne garantit pas l'absence d'allergènes ni l'adaptation à une maladie.")
        nombre = 0
        for r in resultat.recettes[:5]:
            utilises = {i.nom for i in r.ingredients}
            if not utilises or not utilises.issubset(autorises):
                continue
            if any(a.remplacer not in utilises or a.par not in autorises
                   for a in r.alternatives):
                continue
            nombre += 1
            st.subheader(f"{nombre}. {r.nom}")
            st.write("Temps :", r.temps)
            for i in r.ingredients:
                extra = " (à prévoir)" if i.nom not in disponibles else ""
                st.write(f"- {i.nom} : {i.quantite}{extra}")
            st.write("Préparation :")
            for j, etape in enumerate(r.etapes, 1):
                st.write(f"{j}. {etape}")
            st.write("Alternatives :")
            for a in r.alternatives:
                st.write(f"- {a.remplacer} → {a.par}")
            st.divider()
        if nombre < 5:
            st.warning(f"{nombre} recette(s) sur 5 ont passé le filtre.")
    except Exception as e:
        st.error(f"Erreur : {type(e).__name__}, code {getattr(e, 'code', 'N/A')}")