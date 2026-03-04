import requests  # requests to talk to the internet
import json  # For JSON handling
import os  # For environment variables and file paths - Pathlib could be used here too
import logging  # For logging any issues

# Logging configuration
LOG_FILE_PATH = "C:\\Automations\\logs\\SocialFeed.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filename=LOG_FILE_PATH,
    filemode="w",
)


# Facebook API credentials and configuration
FACEBOOK_PAGE_ID = os.getenv("FACEBOOK_PAGE_ID")
ACCESS_TOKEN = os.getenv("FACEBOOK_ACCESS_TOKEN")
API_VERSION = "v23.0"


# Paths for storing images and JSON feed data
IMAGES_FOLDER_PATH = "C:/Automations/homepage-fb-feed/data"
JSON_FILE_PATH = "C:/Automations/homepage-fb-feed/data/feed.json"


# Function to get Facebook feed and process images
def get_facebook_feed():
    try:
        # Ensure the images folder exists
        if not os.path.exists(IMAGES_FOLDER_PATH):
            os.makedirs(IMAGES_FOLDER_PATH)
            logging.info(f"Created folder: {IMAGES_FOLDER_PATH}")

        # Build the Facebook Graph API URL and parameters
        url = f"https://graph.facebook.com/{API_VERSION}/{FACEBOOK_PAGE_ID}/posts"
        params = {
            "fields": "id,message,permalink_url,created_time,full_picture",
            "access_token": ACCESS_TOKEN,
            "limit": 24,  # Fetch the 24 most recent posts
        }

        # Make the API request to fetch posts
        response = requests.get(url, params=params)
        response.raise_for_status()
        posts_data = response.json().get("data", [])
        logging.info(f"Successfully fetched {len(posts_data)} posts from Facebook.")

        # Collect the IDs of the current posts for later cleanup
        current_post_ids = {post["id"] for post in posts_data}

        feed_items = []
        for post in posts_data:
            image_url = post.get("full_picture")
            local_image_path = None

            # Download the post's image if available
            if image_url:
                try:
                    image_filename = f"{post['id'].replace('_', '-')}.jpg"
                    local_image_path = os.path.join(IMAGES_FOLDER_PATH, image_filename)

                    # Only download if the image doesn't already exist
                    if not os.path.exists(local_image_path):
                        image_response = requests.get(image_url, stream=True)
                        image_response.raise_for_status()

                        # Save the image to disk in chunks
                        with open(local_image_path, "wb") as f:
                            for chunk in image_response.iter_content(chunk_size=8192):
                                f.write(chunk)

                except requests.exceptions.RequestException as e:
                    logging.error(
                        f"Failed to write image {image_filename} to disk: {e}"
                    )
                    local_image_path = (
                        None  # Ensure a path is not written if download fails
                    )

            # Build the feed item dictionary
            item = {
                "message": post.get("message", ""),
                "permalink_url": post.get("permalink_url", ""),
                "created_time": post.get("created_time", ""),
                # Store only the image filename, not the full path
                "image_path": (
                    local_image_path.replace(f"{IMAGES_FOLDER_PATH}{os.sep}", "")
                    if local_image_path
                    else None
                ),
            }
            feed_items.append(item)

        # Cleanup Logic - Delete images that are no longer associated with current posts
        logging.info("Starting cleanup: Removing old images no longer in the top 24.")
        all_image_files = os.listdir(IMAGES_FOLDER_PATH)
        for filename in all_image_files:
            # Extract post ID from filename and check if it's in the current posts
            post_id_from_filename = filename.replace("-", "_").split(".")[0]
            if post_id_from_filename not in current_post_ids:
                try:
                    os.remove(os.path.join(IMAGES_FOLDER_PATH, filename))
                    logging.info(f"Deleted old image: {filename}")
                except OSError as e:
                    logging.error(f"Error deleting file {filename}: {e}")

        # Escape ampersands in messages for JSON compatibility
        for item in feed_items:
            if item["message"]:
                item["message"] = item["message"].replace("&", "&amp;")

        # Write the feed items to a JSON file
        with open(JSON_FILE_PATH, "w") as json_file:
            json.dump(feed_items, json_file, indent=4)

        logging.info(
            f"Successfully generated {JSON_FILE_PATH} with {len(feed_items)} posts."
        )

    # Handle API request errors
    except requests.exceptions.RequestException as e:
        logging.error(f"API Request Error: {e}")
    # Handle any other unexpected errors
    except Exception as e:
        logging.error(f"An unexpected error occurred: {e}")


if __name__ == "__main__":
    get_facebook_feed()
