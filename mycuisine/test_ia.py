from google import genai
from getpass import getpass

cle = getpass("Entre ta clé API : ")
client = genai.Client(api_key=cle)

reponse = client.interactions.create(
    model="gemini-3.8-flash",
    input="Réponds uniquement : Connexion réussie !"
)

print(reponse.output_text)