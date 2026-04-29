from google import genai

client = genai.Client(api_key="AIzaSyBaagpEOzSh8kHfJlaikoalcZueITccYWk")

models = client.models.list()
for m in models:
    print(m.name)