from fastmcp import FastMCP

import datetime
import os.path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/calendar"]

mcp = FastMCP(name="Google Calendar MCP")


def authenticate_google_calendar():
  creds = None
  
  if os.path.exists("token.json"):
    creds = Credentials.from_authorized_user_file("token.json", SCOPES)
  
  if not creds or not creds.valid:
    if creds and creds.expired and creds.refresh_token:
      creds.refresh(Request())
    else:
      flow = InstalledAppFlow.from_client_secrets_file(
          "credentials.json", SCOPES
      )
      creds = flow.run_local_server(port=0)
    
    with open("token.json", "w") as token:
      token.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)
    

@mcp.tool()
def list_events(start_time: str, end_time: str, max_results: int = 10):

    """ List upcoming events from Google Calendar.
    Args:
        start_time (str): The start time in RFC3339 format.
        end_time (str): The end time in RFC3339 format.
        max_results (int): The maximum number of events to return.
    """

    service = authenticate_google_calendar()

    result = service.events().list(
        calendarId='primary',
        timeMin=start_time,
        timeMax=end_time,
        maxResults=max_results,
        singleEvents=True,
        orderBy='startTime'
    ).execute()

    events = result.get('items', [])
    return events

@mcp.tool()
def create_event(summary: str, start_time: str, end_time: str, description: str = None, location: str = None):

    """
    Create an event in Google Calendar.
    Args:
        summary (str): The summary or title of the event.
        start_time (str): The start time in RFC3339 format.
        end_time (str): The end time in RFC3339 format.
        description (str, optional): The description of the event.
        location (str, optional): The location of the event.
    """

    service = authenticate_google_calendar()

    event = {
        'summary': summary,
        'description': description,
        'start': {
            'dateTime': start_time,
            'timeZone': 'UTC',
        },
        'end': {
            'dateTime': end_time,
            'timeZone': 'UTC',
        },
    }

    created_event = service.events().insert(calendarId='primary', body=event).execute()
    return created_event

@mcp.tool()
def check_availability(start_time: str, end_time: str):
    """
    Check availability or conflicts for a given time slot in Google Calendar.
    Args:
        start_time (str): The start time in RFC3339 format.
        end_time (str): The end time in RFC3339 format.
    """
    service = authenticate_google_calendar()

    body = {
        "timeMin": start_time,
        "timeMax": end_time,
        "items": [{"id": "primary"}],
    }

    eventsResult = service.freebusy().query(body=body).execute()
    busy_times = eventsResult['calendars']['primary']['busy']
    
    return len(busy_times) == 0  # True if available, False if busy

@mcp.tool()
def delete_event(event_id: str):
    """
    Delete an event from Google Calendar.
    Args:
        event_id (str): The ID of the event to delete.
    """

    service = authenticate_google_calendar()

    service.events().delete(calendarId='primary', eventId=event_id).execute()
    return f"Event with ID {event_id} deleted."

def main():
    mcp.run()

if __name__ == "__main__":
    main()