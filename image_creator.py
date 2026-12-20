from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI()


def get_image_dalle3(prompt):
    response = client.images.generate(
        model="dall-e-3",
        prompt=prompt,
        # size="1792x1024",
        size = "1024x1024",
        quality="standard",
        n=1,
    )

    image_url = response.data[0].url

    return image_url

def get_edits_image_dalle2(prompt):
    response = client.images.edit(
    model="dall-e-2",
    image=open("sunlit_lounge.png", "rb"),
    mask=open("mask.png", "rb"),
    prompt="A sunlit indoor lounge area with a pool containing a flamingo",
    n=1,
    size="1024x1024"
    )
    
    image_url = response.data[0].url
    return image_url

def get_variations_image_dalle2():
    response = client.images.create_variation(
    image=open("image_edit_original.png", "rb"),
    n=2,
    size="1024x1024"
    )

    image_url = response.data[0].url
    return image_url


# url = get_image_dalle3("white futuristic robot holding a store place. Facing left, Purple background color")
# print(url)