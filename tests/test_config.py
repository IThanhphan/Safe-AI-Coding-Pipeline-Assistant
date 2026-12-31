from config.settings import settings
from config.model_config import gemini_config, groq_config

print("=== APPLICATION ===")
print("APP_NAME:", settings.APP_NAME)
print("APP_ENV:", settings.APP_ENV)
print("DEBUG:", settings.DEBUG)

print("\n=== GEMINI ===")
print("MODEL:", gemini_config.model_name)
print("TEMPERATURE:", gemini_config.temperature)
print("MAX_TOKENS:", gemini_config.max_tokens)
print("API_KEY CONFIGURED:", bool(
    gemini_config.api_key.get_secret_value()
))

print("\n=== GROQ ===")
print("MODEL:", groq_config.model_name)
print("TEMPERATURE:", groq_config.temperature)
print("MAX_TOKENS:", groq_config.max_tokens)
print("API_KEY CONFIGURED:", bool(
    groq_config.api_key.get_secret_value()
))