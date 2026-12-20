from script_generator import Script_generator
from langchain.chat_models import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()
# input = input("Enter a title: ")
input = 'AITA?'
bot = Script_generator(llm= ChatOpenAI(model='gpt-4-1106-preview', temperature= .8))
# text = bot.get_text('.\knowledge_base\Knowledge base.docx')
# text = [story.replace('\n', ' ').replace('\r', ' ').replace("\'", "´") for story in text]
# print(text)
bot.connect_to_pinecone()
# bot.add_indexes_to_pinecone(text) # DEBUGGING
bot.pinecone_from_existing()
# bot.add_conversation_to_pinecone(text
response = bot.docsearch.similarity_search(query= input, k= 2)
response = [answer.page_content for answer in response]
# text = """"""
# for answer in response:
#     text += f'{answer} \n'
# print(text)
reformulated_query = bot.formulate_answer(response)
finish_response = bot.run_chain(input, reformulated_query)
print(finish_response)
