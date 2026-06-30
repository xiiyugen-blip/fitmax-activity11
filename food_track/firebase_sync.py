import json
import uuid
import urllib.parse
import urllib.request
import logging

from django.conf import settings

logger = logging.getLogger(__name__)

FIREBASE_PATH = 'food_database'


def get_database_url():
    config = getattr(settings, 'FIREBASE_CONFIG', {})
    database_url = config.get('databaseURL')
    if not database_url:
        raise ValueError('Firebase databaseURL is not configured.')
    return database_url.rstrip('/')


def build_query_params(params):
    if not params:
        return ''
    return '&'.join(f'{urllib.parse.quote_plus(str(k))}={urllib.parse.quote_plus(str(v))}' for k, v in params.items())


def get_auth_params():
    secret = getattr(settings, 'FIREBASE_DATABASE_SECRET', '')
    if secret:
        return {'auth': secret}
    return {}


def firebase_request(path, method='GET', data=None, params=None):
    url = f"{get_database_url()}/{path}.json"
    all_params = get_auth_params()
    if params:
        all_params.update(params)
    if all_params:
        url = f"{url}?{build_query_params(all_params)}"
    payload = None
    headers = {'Content-Type': 'application/json'}
    if data is not None:
        payload = json.dumps(data).encode('utf-8')
    request = urllib.request.Request(url, data=payload, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            raw = response.read().decode('utf-8')
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as error:
        body = error.read().decode('utf-8')
        logger.error('Firebase request failed %s %s %s', method, url, body)
        return None
    except Exception as error:
        logger.exception('Firebase request error for %s %s', method, url)
        return None


def normalize_text(value):
    return (value or '').strip().lower()


def build_food_payload(obj, user=None):
    food_name = obj.food_name or ''
    created_by_name = getattr(user, 'username', None) if user else getattr(obj.created_by, 'username', None if obj.created_by else None)
    return {
        'id': obj.firebase_id or '',
        'food_name': food_name,
        'food_name_lower': normalize_text(food_name),
        'calories': obj.calories or 0,
        'protein': obj.protein or 0,
        'carbs': obj.carbs or 0,
        'fats': obj.fats or 0,
        'date_created': obj.date_created.isoformat() if getattr(obj, 'date_created', None) else None,
        'created_by_id': getattr(obj.created_by, 'id', None) if obj.created_by else None,
        'created_by_name': created_by_name,
    }


def find_food_item_by_name(food_name):
    normalized = normalize_text(food_name)
    response = firebase_request(
        FIREBASE_PATH,
        method='GET',
        params={
            'orderBy': json.dumps('food_name_lower'),
            'equalTo': json.dumps(normalized),
        }
    )
    return response if isinstance(response, dict) else {}


def sync_food_database_record(obj, user=None):
    if not getattr(obj, 'food_name', None):
        return None

    if user and not getattr(obj, 'created_by', None):
        obj.created_by = user

    if obj.firebase_id:
        payload = build_food_payload(obj, user)
        payload['id'] = obj.firebase_id
        result = firebase_request(f'{FIREBASE_PATH}/{obj.firebase_id}', method='PUT', data=payload)
        return obj.firebase_id if result is not None else None

    matches = find_food_item_by_name(obj.food_name)
    key = None
    if matches:
        key = next(iter(matches.keys()), None)

    if key:
        obj.firebase_id = key
        payload = build_food_payload(obj, user)
        payload['id'] = key
        firebase_request(f'{FIREBASE_PATH}/{key}', method='PUT', data=payload)
        obj.save(update_fields=['firebase_id'] if not obj._state.adding else None)
        return key

    new_id = uuid.uuid4().hex
    obj.firebase_id = new_id
    payload = build_food_payload(obj, user)
    payload['id'] = new_id
    result = firebase_request(f'{FIREBASE_PATH}/{new_id}', method='PUT', data=payload)
    if result is not None:
        obj.save(update_fields=['firebase_id'] if not obj._state.adding else None)
        return new_id
    return None


def delete_food_database_record(obj):
    if obj.firebase_id:
        firebase_request(f'{FIREBASE_PATH}/{obj.firebase_id}', method='DELETE')
        return

    matches = find_food_item_by_name(obj.food_name)
    for key in (matches or {}).keys():
        firebase_request(f'{FIREBASE_PATH}/{key}', method='DELETE')
