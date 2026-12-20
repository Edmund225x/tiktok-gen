import os
from PIL import Image, ImageDraw, ImageFont
import textwrap
import requests


def download_image(url, destination):
    response = requests.get(url)
    with open(destination, 'wb') as file:
        file.write(response.content)
        
        
def get_title_image(sample, title, url):    
    # template_path = "title_template.png"
    directory = "./title_images/"
    if not os.path.exists(directory):
        os.makedirs(directory)
    # Phrase to add to the template

    template_path = os.path.join(directory, "title_template.png")
    download_image(url, template_path)
    
    # Maximum desired text width
    max_width = 900

    my_image = Image.open(template_path)

    # Create an ImageDraw object to draw on the image
    image_editable = ImageDraw.Draw(my_image)

    # Set the font to use
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 40)  # You can change the font and size

    # Use textwrap to fit the text to the maximum width
    wrapped_text = textwrap.fill(sample, width=60)  # Split into lines of at most 60 characters

    # Get the text size
    text_width, text_height = image_editable.textsize(wrapped_text, font=font)

    # If the text is wider than the limit, split it into more lines
    if text_width > max_width:
        wrapped_text = textwrap.fill(sample, width=40)  # Lower the max width to split into more lines
        text_width, text_height = image_editable.textsize(wrapped_text, font=font)

    # Work out the position to center the text
    text_x = (my_image.width - text_width) / 2
    text_y = (my_image.height - text_height) / 2

    # Draw the text on the image
    image_editable.text((text_x, text_y), wrapped_text, font=font, fill='black')

    # Save the resulting image
    my_image.save(os.path.join(directory, f"{title}.png"))

# get_title_image(sample = "What is the WORST christmas present you have ever recieved?") 