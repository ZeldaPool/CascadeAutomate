import requests  # requests to talk to the internet
import xml.etree.ElementTree as ET  # To build XML
import logging  # For logging any issues
import os  # For environment variables
import sys  # For system exit and other functions
from pathlib import (
    Path,
)  # For file and directory management (Can be used instead of os.path)
from typing import (
    Dict,
    List,
    Optional,
)  # For type hinting - Mainly for code understanding, not strictly necessary

# Load environment variables for sensitive info
TENANT_ID = os.getenv("TENANT_ID")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
ALL_MEMBERS_GROUP_ID = os.getenv("ALL_MEMBERS_GROUP_ID")

# File paths
BASE_DIR = Path("C:/StaffDirectory/staff_data")
OUTPUT_XML = BASE_DIR / "staff_data.xml"
IMAGE_DIR = BASE_DIR / "images"

# Placeholder image details
PLACEHOLDER_FILENAME = "wcmo-placeholder.jpg"
FULL_PLACEHOLDER_URL = f"/staff-data/images/{PLACEHOLDER_FILENAME}"

# Logging configuration
LOG_FILE_PATH = "C:\\Automations\\logs\\StaffDirectory.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filename=LOG_FILE_PATH,
    filemode="w",
)


# Handshake - To get access token
def get_access_token(session: requests.Session) -> Optional[str]:
    url = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
    data = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "scope": "https://graph.microsoft.com/.default",
    }
    try:
        response = session.post(url, data=data)
        response.raise_for_status()
        return response.json().get("access_token")
    except requests.exceptions.RequestException as e:
        logging.error(f"Error getting access token: {e}")
        return None


# Roll call - To get all group members
def get_all_group_members(session: requests.Session, group_id: str) -> List[Dict]:
    members = []
    url = f"https://graph.microsoft.com/v1.0/groups/{group_id}/members?$select=displayName,jobTitle,department,mail,businessPhones,userPrincipalName,accountEnabled"

    while url:
        try:
            response = session.get(url)
            response.raise_for_status()
            data = response.json()
            members.extend(data.get("value", []))
            url = data.get("@odata.nextLink")
        except requests.exceptions.RequestException as e:
            logging.error(f"Error getting group members: {e}")
            break
    return members


# Photographer - To get user photo
def get_user_photo(
    session: requests.Session, user_principal_name: str
) -> Optional[bytes]:
    url = f"https://graph.microsoft.com/v1.0/users/{user_principal_name}/photo/$value"
    try:
        response = session.get(url, stream=True)
        if response.status_code == 200:
            return response.content
        if response.status_code != 404:
            logging.warning(
                f"Failed to get photo for {user_principal_name}. Status: {response.status_code}"
            )
    except requests.exceptions.RequestException as e:
        logging.error(f"Error getting photo for {user_principal_name}: {e}")
    return None


# Main Event
def main():
    # Setting up session
    with requests.Session() as session:
        access_token = get_access_token(session)
        if not access_token:
            logging.critical("Could not retrieve access token. Exiting.")
            sys.exit(1)

        session.headers.update({"Authorization": f"Bearer {access_token}"})

        # Ensure image directory exists
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)
        existing_image_files = {f.name for f in IMAGE_DIR.glob("*.jpg")}

        # Call the roll call function to get all group members
        all_members = get_all_group_members(session, ALL_MEMBERS_GROUP_ID)
        if not all_members:
            logging.warning("No members retrieved from the group. Exiting.")
            sys.exit()

        # Bouncer Check - Filters active members
        active_members = sorted(
            [m for m in all_members if m.get("accountEnabled")],
            key=lambda m: m.get("displayName", "").strip().lower(),
        )

        # Builder - Contructs XML and manages images location
        staff_element = ET.Element("staff")
        current_image_files = set()

        for person in active_members:
            user_principal_name = person.get("userPrincipalName")
            if not user_principal_name:
                continue

            member_elem = ET.SubElement(staff_element, "member")

            def get_clean_text(key: str) -> str:
                value = person.get(key, "") or ""
                return value.replace("&", "and")

            ET.SubElement(member_elem, "name").text = get_clean_text("displayName")
            ET.SubElement(member_elem, "position").text = get_clean_text("jobTitle")
            ET.SubElement(member_elem, "department").text = get_clean_text("department")
            ET.SubElement(member_elem, "email").text = get_clean_text("mail")

            phone_list = person.get("businessPhones", [])
            ET.SubElement(member_elem, "phone").text = (
                phone_list[0] if phone_list else ""
            ).replace("&", "and")

            filename = f"{user_principal_name.split('@')[0]}.jpg"
            filepath = IMAGE_DIR / filename
            picture_elem = ET.SubElement(member_elem, "picture")

            photo_content = get_user_photo(session, user_principal_name)
            if photo_content:
                try:
                    filepath.write_bytes(photo_content)
                    picture_elem.text = f"/staff-data/images/{filename}"
                    current_image_files.add(filename)
                except IOError as e:
                    logging.error(f"Error writing image for {user_principal_name}: {e}")
                    picture_elem.text = FULL_PLACEHOLDER_URL
            else:
                logging.warning(
                    f"No photo for {user_principal_name}. Using placeholder."
                )
                picture_elem.text = FULL_PLACEHOLDER_URL

        # Cleanup - Remove old images not in current members
        images_to_remove = existing_image_files - current_image_files
        images_to_remove.discard(PLACEHOLDER_FILENAME)

        for image_filename in images_to_remove:
            try:
                (IMAGE_DIR / image_filename).unlink()
                logging.info(f"Removed old image: {image_filename}")
            except OSError as e:
                logging.error(f"Error removing image {image_filename}: {e}")

        ET.indent(staff_element, space="  ")  # Pretty print the XML
        tree = ET.ElementTree(staff_element)  # Create the tree structure

        try:
            tree.write(
                OUTPUT_XML, encoding="utf-8", xml_declaration=True
            )  # Write to file
            logging.info(f"Successfully generated XML file at: {OUTPUT_XML}")
        except IOError as e:
            logging.error(f"Failed to write XML file: {e}")


if __name__ == "__main__":
    main()
