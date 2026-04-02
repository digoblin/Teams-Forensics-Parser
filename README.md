# Teams Communication Data Parser

## Overview
This script parses Microsoft Teams communication data exported ([from ms_teams_parser by Alex Bilz](https://github.com/lxndrblz/forensicsim/?tab=readme-ov-file#standalone-parser-usage)) in JSON format and extracts structured information about users, meetings, messages, and calls. It's designed to analyze Teams data for investigation or audit purposes. This script is based on [hexseven's Teams-artifact-parser](https://github.com/hexseven/Teams-artifacts-parser) but updated, since I was having many errors.

## Purpose
The **Teams_parser.py** script processes raw Teams data and generates human-readable reports containing:
- **Users**: All participants identified in the Teams data with their display names
- **Meetings**: Meeting details including participants, start/end times, topics, and URLs
- **Messages**: Conversation transcripts with timestamps, creators, and associated files
- **Calls**: Call logs including call type, direction, participants, and duration

## Key Features

### Data Extraction
- Extracts users from mentions, members lists, and call participants
- Parses nested JSON structures containing encoded bytes and complex metadata
- Decodes byte-encoded strings and JSON objects
- Handles timestamp conversions to human-readable formats (UTC-aware)

### Output Formats
- **teams_users.json**: JSON file with user IDs and associated display names
- **teams_meetings.txt**: Formatted text file with meeting details, sorted by date
- **teams_messages.txt**: Conversation transcript with file attachments tracked
- **teams_calls.txt**: Call log with participant information and call states

### Features
- Resolves user IDs to display names throughout all outputs
- Tracks file attachments in messages with file types and URLs
- Supports merged/override user names via a known users JSON file
- Filters output by data type (users, calls, messages, meetings)

## Usage

```bash
python Teams_parser.py <input_json_file> [options]
```

### Arguments
- `input_json_file` (required): JSON file containing Teams data (from ms_teams_parser)
- `-o, --output`: Output directory (default: `./output/`)
- `-a, --all`: Extract all data (users, calls, messages, and meetings)
- `-u, --users`: Extract user information
- `-c, --calls`: Extract call logs
- `-m, --messages`: Extract message content
- `-t, --meetings`: Extract meeting information
- `-k, --knownusers`: Path to JSON file with known user names to override parsed names

### Examples

```bash
# Extract all information
python Teams_parser.py data.json -a

# Extract only calls and messages to custom output directory
python Teams_parser.py data.json -c -m -o ./analysis/

# Uses known user names from a separate file
python Teams_parser.py data.json -a -k known_users.json
```

## Output Files

All output files are written to the specified output directory (default: `./output/`)

| File | Content |
|------|---------|
| `teams_users.json` | User ID to names mapping in JSON format |
| `teams_meetings.txt` | Meeting reports sorted by date |
| `teams_messages.txt` | Conversation transcripts organized by conversation ID |
| `teams_calls.txt` | Call logs with participant and timing details |

## Requirements
- Python 3.x
