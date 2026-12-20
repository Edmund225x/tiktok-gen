from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
from langchain.chat_models import ChatOpenAI
from langchain.memory import VectorStoreRetrieverMemory
from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import Pinecone
import pinecone
from os import getenv
from docx import Document
import cohere
import re

template = """
You are a very useful tool whose ONLY role is to create a story about the topic
the user wants. 
It has to have a 'Reddit' style, so it has to be a story about a personal or relatives experience.
The user will give you a title and you will have to create a story about it.

This is the title:
{title}

Similar stories about the topic:
{database_info}

Use it as inspiration to create your own story, copy only the format.
Use it if necessary

Remember: ONLY ANSWER WITH THE STORY, NOTHING ELSE
The story should have more or less 1000 characters.
"""

class Script_generator():
    def __init__(self, llm) -> None:
        self.template = template
        self.embeddings = OpenAIEmbeddings()
        self.connect_to_cohere()
        self.set_prompt()
        self.llm = llm
        self.create_chain()

    
    def get_text(self, text):
        doc = Document(text)
        complete_text = "\n".join([p.text for p in doc.paragraphs])
        split_keyword = "Title:"
        
        articles_list = []
        current_section = ""
        
        for line in complete_text.splitlines():
            if split_keyword in line:
                if current_section:
                    articles_list.append(current_section)
                current_section = line
            else:
                current_section += "\n" + line

        if current_section:
            articles_list.append(current_section)

        articles_list = [story.replace('Title:', '') for story in articles_list]
        return articles_list
    
    def formulate_answer(self, database):
        answer_to_chain = ""
        counter = 0
        for answer in database:
            answer_to_chain += f"""
    MATCH NUMBER {counter}:
    {answer}
    -------------------------------------------------
    """
            counter += 1
        print("THIS IS ANSWER TO CHAIN ", answer_to_chain)

        return answer_to_chain

        
    
    def connect_to_pinecone(self):
        pinecone.init(
            api_key= getenv("PINECONE_API_KEY"),
            environment= getenv("ENVIRONMENT_API_KEY")
        )
        self.index_name = getenv("INDEX_PINECONE")
        if self.index_name not in pinecone.list_indexes():
            pinecone.create_index(
            name=self.index_name,
            metric='cosine',
            dimension=1536  
        )           
            
    def add_indexes_to_pinecone(self, text):
        self.docsearch = Pinecone.from_texts(
            texts= text,
            embedding= self.embeddings,
            index_name= self.index_name
        )
        
    def add_conversation_to_pinecone(self, client, coach):
        
        conversation_list = []
        conversation_template = f"""
Client
{client}         
            
Coach
{coach}
"""
        conversation_list.append(conversation_template)
             
        self.add_indexes_to_pinecone(conversation_list)
            
        print("Conversation added to Pinecone")

    def pinecone_from_existing(self):
        self.docsearch = Pinecone.from_existing_index(
            embedding= self.embeddings,
            index_name= self.index_name
        )

    def run_pinecone(self):  
        self.docsearch = Pinecone.from_existing_index(
            embedding= self.embeddings,
            index_name= self.index_name
        )    
    
    
    def connect_to_cohere(self):
        self.co = cohere.Client(api_key=getenv("COHERE_API_KEY"))
        print("Cohere connected")

    def cohere_rerank(self, query, docs):
        results = self.co.rerank(query= query, documents= docs, top_n= 3, model= 'rerank-multilingual-v2.0')
        print("This is the result: ", results)
        return results
    

    def set_prompt(self):
        self.prompt = PromptTemplate(
            input_variables=["title", "database_info"],
            template= self.template
        )

    def create_chain(self):
        self.chain = LLMChain(llm=self.llm, prompt=self.prompt, verbose= True)
    
    def run_chain(self,title ,database_info):
        response = self.chain.run(title= title, database_info= database_info)
        return response
    
# def get_title(bot: Script_generator, title: str):
#     bot.connect_to_pinecone()
#     bot.pinecone_from_existing()
#     response = bot.docsearch.similarity_search(query= title, k= 2)
#     response = [answer.page_content for answer in response]
#     reformulated_query = bot.formulate_answer(response)
#     finish_response = bot.run_chain(title, reformulated_query)
#     print(finish_response)
#     return finish_response

def get_title(title: str):
    bot = Script_generator(llm= ChatOpenAI(model='gpt-4-1106-preview', temperature= .8))
    bot.connect_to_pinecone()
    bot.pinecone_from_existing()
    response = bot.docsearch.similarity_search(query= title, k= 2)
    response = [answer.page_content for answer in response]
    reformulated_query = bot.formulate_answer(response)
    finish_response = bot.run_chain(title, reformulated_query)
    print(finish_response)
    return finish_response