from dotenv import load_dotenv
load_dotenv()

from src.agent import app
result = app.invoke({"question":"write a function that...","retries":0})
print(result)
