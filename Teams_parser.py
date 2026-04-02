from fileinput import filename
import json
from datetime import datetime, timezone
import argparse
import os
import codecs
from turtle import pu


all_users = None


def decode_bytes_json(s):
    if isinstance(s, str) and (s.startswith("b'") or s.startswith('b"')):
        s = s[2:-1]  # remove b' '
        # convert escapes \x.. into bytes
        s = codecs.decode(s, 'unicode_escape')
        return json.loads(s)
    return s


def decode_bytes_string(s):
    if isinstance(s, str) and s.startswith("b'"):
        s = s[2:-1]
        return codecs.decode(s, 'unicode_escape')
    return s


def get_date_from_timestamp(ts):
    if isinstance(ts, str):
        ts = int(ts)
    return datetime.fromtimestamp(ts/1000).strftime("%Y-%m-%d %H:%M:%S")


def find_key(obj, target_key, results=None):
    if results is None:
        results = []

    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == target_key:
                if v is not None and len(v) > 0:
                    results.append(decode_bytes_json(v))
                find_key(v, target_key, results)

    elif isinstance(obj, list):
        for item in obj:
            find_key(item, target_key, results)

    return results


def get_meetings(data):
    meetings = {}
    for entry in data:
        if entry['record_type'] == "meeting":
            # fetch the whole object
            meetings[entry['id']] = entry
    return meetings


def parse_meet_members(members):
    result = []
    for member in members:
        uid = member['id']
        if uid in all_users:
            result.append(all_users[uid]['names'])
        else:
            result.append(uid)
    return result
        

def get_user_name(uid):
    result = uid
    if uid in all_users:
        result = all_users[uid]['names']
    return result


def get_conversations(data):
    result = []
    for entry in data:
        if entry['record_type'] == "message":
            # fetch the whole object
            result.append(entry)
    return result

def get_calls(data):
    result = []
    for entry in data:
        if entry['record_type'] == "call":
            # fetch the whole object
            result.append(entry)
    return result


def get_talks_users(conversation):
    result = []
    for talk in conversation['talks']:
        creator = talk['creator']
        if creator not in result:
            result.append(creator)
    return result

def calls_details(calls):
    results = []
    for call in calls:
        result = {}
        try:
            result["version"] = datetime.fromisoformat(call['version'].replace("Z", "+00:00"))
            result["creator"] = get_user_name(call['creator'])
            props = decode_bytes_json(call['properties'])
            call_log = decode_bytes_json(props['call-log'])
            result["startTime"] = datetime.fromisoformat(call_log['startTime'].replace("Z", "+00:00"))
            result["endTime"] = datetime.fromisoformat(call_log['endTime'].replace("Z", "+00:00"))
            result["callType"] = call_log['callType']
            result["callDirection"] = call_log['callDirection']
            result["callState"] = call_log['callState']
            result["originator"] = get_user_name(call_log['originator'])
            result["target"] = get_user_name(call_log['target'])
            result["callId"] = call_log['callId']
            result["participants"] = []
            if call_log['participants'] is not None:
                for partic in call_log['participants']:
                    result["participants"].append(get_user_name(partic))
            result["sessionType"] = call_log['sessionType']
        except Exception as err:
            import pudb; pu.db
            print(f"Error parsing call details: {call} | {err}")
        results.append(result)
    return results


def get_conversations_details(conversations):
    result = {}
    for conversation in conversations:
        cid = conversation['conversationId']
        content = conversation['content']
        creator = get_user_name(conversation['creator'])
        date = datetime.fromisoformat(conversation['createdTime'].replace("Z", "+00:00"))
        props = decode_bytes_json(conversation['properties'])
        associated_files = []
        # parse the files field
        if 'files' in props:
            files = decode_bytes_json(props['files'])
            if len(files) > 0:
                for file in files:
                    filename = decode_bytes_string(file['fileName'])
                    fileinfo = decode_bytes_json(file['fileInfo'])
                    fileurl = ""
                    if 'fileUrl' in fileinfo:
                        fileurl = fileinfo['fileUrl']
                    object_url = ""
                    if 'objectUrl' in file:
                        object_url = file['objectUrl']
                    file_type = file['fileType']
                    associated_files.append({'filename':filename,'file_type':file_type, 'fileurl':fileurl, 'object_url': object_url})
        talk = {'creator':creator, 'content':content, 'date':date, 'files':associated_files}
        if cid in result:
            new_talks = result[cid]['talks']
            new_talks.append(talk)
            result[cid]['talks'] = new_talks
        else:
            result[cid] = {'talks':[talk]}
    return result
            


def get_meet_details(meet):
    temp = {}
    try:
        if 'threadProperties' in meet:
            t_prop = meet['threadProperties']
            if 'topic' in t_prop:
                temp['topic'] = decode_bytes_string(t_prop['topic'])
            if 'creator' in t_prop:
                temp['creator_id'] = t_prop['creator']
            if 'createdat' in t_prop:
                temp['created_at'] = get_date_from_timestamp(t_prop['createdat'])
            if 'tenantid' in t_prop:
                temp['tenant_id'] = t_prop['tenantid']
            if 'version' in t_prop:
                temp['t_prop_version'] = get_date_from_timestamp(t_prop['version'])
            if 'lastjoinat' in t_prop:
                temp['lastjoinat'] = get_date_from_timestamp(t_prop['lastjoinat'])
            if 'sharehistorytime' in t_prop:
                temp['sharehistorytime'] = get_date_from_timestamp(t_prop['sharehistorytime'])
            if 'meeting' in t_prop:
                meet_details = decode_bytes_json(t_prop['meeting'])
                temp['detail_subject'] = decode_bytes_string(meet_details['subject'])
                temp['detail_startTime'] = decode_bytes_string(meet_details['startTime'])
                temp['detail_endTime'] = decode_bytes_string(meet_details['endTime'])
                if 'meetingJoinUrl' in meet_details:
                    temp['detail_meetingJoinUrl'] = decode_bytes_string(meet_details['meetingJoinUrl'])
                temp['detail_exchangeId'] = decode_bytes_string(meet_details['exchangeId'])
                temp['detail_iCalUid'] = decode_bytes_string(meet_details['iCalUid'])
                temp['detail_eventType'] = decode_bytes_string(meet_details['eventType'])
                temp['detail_organizerId'] = decode_bytes_string(meet_details['organizerId'])
        members = parse_meet_members(meet['members'])
        temp['members'] = members
        temp['meet_id'] = meet['id']
        temp['version'] = get_date_from_timestamp(meet['version'])
        # set the sorting datetime to use
        dt = datetime.strptime(temp['version'], "%Y-%m-%d %H:%M:%S")
        if 'detail_startTime' in temp:
            dt = datetime.fromisoformat(temp['detail_startTime'].replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        temp['date_sort'] = dt
    except Exception as err:
        print(err)
    return temp
    

def parse_users(data):
    users = {}
    # first do a mentions reckon
    result = find_key(data, "mentions")
    for mentions in result:
        for mention in mentions:
            try:
                uid = mention['mri']
                display_name = decode_bytes_string(mention['displayName'])
                add_name(uid, display_name, users, "mentions")
            except Exception as err:
                print(f"Error parsing mention: {mention} | {err}")
    # then a reckon with members            
    result = find_key(data, "members")
    for members in result:
        for member in members:
            uid = member['id']
            friendly_name = None
            if 'friendlyName' in member:
                friendly_name = decode_bytes_string(member['friendlyName'])
                add_name(uid, friendly_name, users, "members")
    # add originatorParticipant from call logs
    result = find_key(data, "originatorParticipant")
    for element in result:
        if 'displayName' in element:
            uid = element['id']
            name = decode_bytes_string(element['displayName'])
            add_name(uid, name, users, "orig.Participant")
    # add targetParticipant from call logs
    result = find_key(data, "targetParticipant")
    for element in result:
        if 'displayName' in element:
            uid = element['id']
            name = decode_bytes_string(element['displayName'])
            add_name(uid, name, users, "targetParticipant")
                
    return users


#adds a new name for the user id, if it does not exist
def add_name(uid, name, users, utype="parsed"):
    if uid in users:
        if name is not None and name not in users[uid]['names']:
            users[uid]['names'].append(name)
    elif name is None or name == "":
        users[uid] = {'names':[], 'type':utype}
    else:
        users[uid] = {'names':[name], 'type':utype}


def write_to_file(dictionaryList, filename):
    i = 1
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f'Count of items = {len(dictionaryList)}\n')
        for row in range(len(dictionaryList)):
            f.write('+' + '-' * 40 + '\n')
            f.write(f'Item = {i}/{len(dictionaryList)}\n')
            for key, value in dictionaryList[row].items():
                f.write(f'[*] {key}: {value}\n')
            i += 1

# {
# far1:{ 'talks':[{'date':"2024-08-15 11:06:27.518000",'user':'john'},{'date':"2024-09-15 11:06:27.518000",'user':'rute'}]},
# far2:{'talks':[{'date':"2023-08-15 11:06:27.518000",'user':'mark'},{'date':"2023-10-15 11:06:27.518000",'user':'maro'}]}
# }


def print_messages(messages, filename):
    with open(filename, 'w', encoding='utf-8') as f:
        #sort conversations
        for cid in sorted(messages, key=lambda k: min(t["date"] for t in messages[k]["talks"])):
            users = get_talks_users(messages[cid])
            f.write(f"\n--------------\nConversation: {cid} | Users: {users}\n")
            for talk in sorted(messages[cid]['talks'], key=lambda x: x['date']):
                if len(talk['files']) > 0:
                    f.write(f"[{talk['date']}]({talk['creator']}): {talk['content']} | files: {talk['files']}\n")
                else:
                    f.write(f"[{talk['date']}]({talk['creator']}): {talk['content']}\n")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('file', help='Input json file for analyze. This should come from ms_teams_parser')
    parser.add_argument('-o', '--output', default='./output', help='Name of output dir. default: ./output/')
    parser.add_argument('-a', '--all', action='store_true', help='Retrieve all information (users, calls, messages and meetings).')
    parser.add_argument('-u', '--users', action='store_true', help='Get users present in Teams.')
    parser.add_argument('-c', '--calls', action='store_true', help='Get information about calls.')
    parser.add_argument('-m', '--messages', action='store_true', help='Get message content.')
    parser.add_argument('-t', '--meetings', action='store_true', help='Get meeting information.')
    # The known users helps using more clean names if the users file is edited.
    parser.add_argument('-k', '--knownusers', help='Provide a JSON file with known users')
    args = parser.parse_args()

    # handle input file
    inputFile = args.file
    data = None
    with open(inputFile, 'r', encoding='utf-8') as file:
        data = json.load(file)  # Load the JSON data

    # Create the output directory if it doesn't exist
    os.makedirs(args.output, exist_ok=True)

    # Parse all users first, so we can use the names in other sections
    all_users = parse_users(data)
    if args.all:
        args.users = True
        args.calls = True
        args.messages = True
        args.meetings = True
    if args.knownusers:
        #load the known usernames
        with open(args.knownusers,'r') as f:
            known = json.load(f)
        for uid in known:
            #if user is known, override
            if uid in all_users:
                all_users[uid] = known[uid]
    if args.users:
        user_filename = os.path.join(args.output, 'teams_users.json')
        with open(user_filename,'w') as f:
            f.write(json.dumps(all_users, ensure_ascii=False))
        print(f"Users information written to {user_filename}")
    if args.meetings:
        meets = get_meetings(data)
        all_meets = []
        for key in meets:
            all_meets.append(get_meet_details(meets[key]))
        sorted_meets = sorted(all_meets, key=lambda x: x['date_sort'])
        filename = os.path.join(args.output, 'teams_meetings.txt')
        write_to_file(sorted_meets, filename)
        print(f"Meetings information written to {filename}")
    if args.messages:
        conversations = get_conversations(data)
        conv_details = get_conversations_details(conversations)
        filename = os.path.join(args.output, 'teams_messages.txt')
        print(f"Messages information written to {filename}")
        print_messages(conv_details, filename)
    if args.calls:
        calls = get_calls(data)
        call_details = calls_details(calls)
        derp = sorted(call_details, key=lambda x: x['startTime'])
        filename = os.path.join(args.output, 'teams_calls.txt')
        write_to_file(derp, filename)
        print(f"Calls information written to {filename}")

