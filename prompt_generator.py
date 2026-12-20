
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
from langchain.chat_models import ChatOpenAI
import openai
from dotenv import load_dotenv

load_dotenv()

template = """
You are a very useful tool whose ONLY role is to create prompts for an image creator ai.
You will receive a title from a Reddit post. You will have to extract the key words and create a prompt with them.

This is an example:
Title: "I just got my first dose of the vaccine and I feel like I'm going to die"
Prompt: "Image of a person who just got the vaccine and feels like they are going to die."

This is the title:
{title}

REMEMBER: ONLY ANSWER WITH THE PROMPT, NOTHING ELSE
"""

class Bot():
    def __init__(self) -> None:
        self.template = template
        self.llm = ChatOpenAI(model= 'gpt-3.5-turbo', temperature= .8)
        self.set_prompt()
        self.create_chain()
        
        
    def set_prompt(self):
        self.prompt = PromptTemplate(
            template= self.template,
            input_variables= ['title']
        )
        
    def create_chain(self):
        self.chain = LLMChain(
            llm= self.llm,
            prompt= self.prompt,
            verbose= True
        )
        
    def run_chain(self, title):
        answer = self.chain.predict(title= title)
        return answer
        

# bot = Bot()
# response = bot.run_chain("As a straight guy, what is the biggest turn-off you've ever had on a first date with a girl?")
# print(response)