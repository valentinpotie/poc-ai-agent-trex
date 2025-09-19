#      _____                  _____                  _____                           
#     /\    \                /\    \                /\    \                 ______    
#    /::\    \              /::\    \              /::\    \               |::|   |   
#    \:::\    \            /::::\    \            /::::\    \              |::|   |   
#     \:::\    \          /::::::\    \          /::::::\    \             |::|   |   
#      \:::\    \        /:::/\:::\    \        /:::/\:::\    \            |::|   |   
#       \:::\    \      /:::/__\:::\    \      /:::/__\:::\    \           |::|   |   
#       /::::\    \    /::::\   \:::\    \    /::::\   \:::\    \          |::|   |   
#      /::::::\    \  /::::::\   \:::\    \  /::::::\   \:::\    \         |::|   |   
#     /:::/\:::\    \/:::/\:::\   \:::\____\/:::/\:::\   \:::\    \ ______|::|___|___ ____ 
#    /:::/  \:::\____/:::/  \:::\   \:::|   |/:::/__\:::\   \:::\____\|:::::::::::::::::|    |
#   /:::/    \::/    /\::/    |::::\ /:::|____|\:::\   \:::\   \::/    /|:::::::::::::::::|____|
#  /:::/    / \/____/  \/____|:::::\/:::/    /  \:::\   \:::\   \/____/  ~~~~~~|::|~~~|~~~      
# /:::/    /                  |:::::::::/    /    \:::\   \:::\    \          |::|   |   
#/:::/    /                   |::|\::::/    /      \:::\   \:::\____\         |::|   |   
#\::/    /                    |::| \::/____/        \:::\   \::/    /          |::|   |   
# \/____/                     |::|  ~|                \:::\   \/____/           |::|   |   
#                             |::|   |                 \:::\    \              |::|   |   
#                             \::|   |                  \:::\____\             |::|   |   
#                              \:|   |                   \::/    /             |::|___|   
#                               \|___|                    \/____/               ~~         
#
# 
# 
#  ==============================================================================
# app.py - Serveur principal Flask pour le POC TREX AI Copilot
# VERSION FINALE STABILISÉE
# ==============================================================================

# --- Imports ---
import time
import json
import boto3
from botocore.config import Config
from flask import Flask, request, jsonify, send_from_directory

# ==============================================================================
# --- Configuration Globale ---
# ==============================================================================

MODEL_ID = 'anthropic.claude-3-haiku-20240307-v1:0'
AWS_REGION = "us-east-1"
CACHE_DURATION_SECONDS = 600
BOTO_CONFIG = Config(retries={'max_attempts': 2, 'mode': 'adaptive'})

app = Flask(__name__, static_url_path='', static_folder='.')
bedrock_cache = {}

try:
    session = boto3.Session(region_name=AWS_REGION)
    bedrock_client = session.client('bedrock-runtime', config=BOTO_CONFIG)
except Exception as e:
    bedrock_client = None
    print(f"CRITICAL: AWS clients could not be initialized. Error: {e}")

# ==============================================================================
# --- Base de Données "en mémoire" ---
# ==============================================================================

db_data = [
    { "id": "MSC_CNSHA_FRLEH_FREIGHT_40HC", "cost_type": 'FREIGHT', "price": 1250, "currency": 'USD', "carrier_supplier": 'MSC', "node_origin_code": 'CNSHA', "node_destination_code": 'FRLEH', "equipment_type": '40ft HC'},
    { "id": "MSC_CNSHA_FRLEH_FREIGHT_20FT", "cost_type": 'FREIGHT', "price": 800, "currency": 'USD', "carrier_supplier": 'MSC', "node_origin_code": 'CNSHA', "node_destination_code": 'FRLEH', "equipment_type": '20ft'},
    { "id": "MAERSK_SGSIN_DEHAM_FREIGHT_40HC", "cost_type": 'FREIGHT', "price": 1450, "currency": 'USD', "carrier_supplier": 'MAERSK', "node_origin_code": 'SGSIN', "node_destination_code": 'DEHAM', "equipment_type": '40ft HC'},
    { "id": "MAERSK_SGSIN_DEHAM_FREIGHT_20FT", "cost_type": 'FREIGHT', "price": 950, "currency": 'USD', "carrier_supplier": 'MAERSK', "node_origin_code": 'SGSIN', "node_destination_code": 'DEHAM', "equipment_type": '20ft'},
    { "id": "DHL_USJFK_FRCDG_FREIGHT_PALLET", "cost_type": 'FREIGHT', "price": 2100, "currency": 'USD', "carrier_supplier": 'DHL', "node_origin_code": 'USJFK', "node_destination_code": 'FRCDG', "equipment_type": 'AIRCRAFT PALLET'},
    { "id": "GEFCO_ITMIL_FRMRS_FREIGHT_TRUCK", "cost_type": 'FREIGHT', "price": 980, "currency": 'EUR', "carrier_supplier": 'GEFCO', "node_origin_code": 'ITMIL', "node_destination_code": 'FRMRS', "equipment_type": 'TRUCK' },
    { "id": "CMA-CGM_CNYTN_NLRTM_FREIGHT_40HC", "cost_type": 'FREIGHT', "price": 1850, "currency": 'USD', "carrier_supplier": 'CMA CGM', "node_origin_code": 'CNYTN', "node_destination_code": 'NLRTM', "equipment_type": '40ft HC'},
    { "id": "CMA-CGM_CNYTN_NLRTM_FREIGHT_20FT", "cost_type": 'FREIGHT', "price": 1100, "currency": 'USD', "carrier_supplier": 'CMA CGM', "node_origin_code": 'CNYTN', "node_destination_code": 'NLRTM', "equipment_type": '20ft'},
    { "id": "HAPAG-LLOYD_DEHAM_USNYC_FREIGHT_40HC", "cost_type": 'FREIGHT', "price": 2200, "currency": 'USD', "carrier_supplier": 'Hapag-Lloyd', "node_origin_code": 'DEHAM', "node_destination_code": 'USNYC', "equipment_type": '40ft HC'},
    { "id": "MSC_CNYTN_BEANR_FREIGHT_40HC", "cost_type": 'FREIGHT', "price": 1350, "currency": 'USD', "carrier_supplier": 'MSC', "node_origin_code": 'CNYTN', "node_destination_code": 'BEANR', "equipment_type": '40ft HC'},
    { "id": "MSC_CNYTN_BEANR_FREIGHT_20FT", "cost_type": 'FREIGHT', "price": 850, "currency": 'USD', "carrier_supplier": 'MSC', "node_origin_code": 'CNYTN', "node_destination_code": 'BEANR', "equipment_type": '20ft'},
    { "id": "COSCO_CNSHA_SGSIN_FREIGHT_20FT", "cost_type": 'FREIGHT', "price": 450, "currency": 'USD', "carrier_supplier": 'COSCO', "node_origin_code": 'CNSHA', "node_destination_code": 'SGSIN', "equipment_type": '20ft'},
    { "id": "MAERSK_CNSHA_USLAX_FREIGHT_40HC", "cost_type": 'FREIGHT', "price": 2500, "currency": 'USD', "carrier_supplier": 'MAERSK', "node_origin_code": 'CNSHA', "node_destination_code": 'USLAX', "equipment_type": '40ft HC'},
    { "id": "KUEHNE+NAGEL_HKHKG_FRCDG_FREIGHT_ULD", "cost_type": 'FREIGHT', "price": 3200, "currency": 'EUR', "carrier_supplier": 'Kuehne+Nagel', "node_origin_code": 'HKHKG', "node_destination_code": 'FRCDG', "equipment_type": 'ULD CONTAINER'},
    { "id": "GEFCO_ESVLC_FRTLS_FREIGHT_SEMI", "cost_type": 'FREIGHT', "price": 850, "currency": 'EUR', "carrier_supplier": 'GEFCO', "node_origin_code": 'ESVLC', "node_destination_code": 'FRTLS', "equipment_type": 'SEMI-TRAILER'}
]
GEOGRAPHIC_MAPPING = { "chine": ["CNSHA", "CNYTN"] }

# ==============================================================================
# --- Fonctions Coeur du Métier ---
# ==============================================================================

def analyze_text_with_bedrock(text_to_analyze):
    """
    Interroge l'IA Bedrock pour transformer une instruction en langage naturel
    en un plan d'action JSON structuré. Utilise un cache et nettoie la réponse de l'IA.
    """
    if not bedrock_client:
        raise Exception("Bedrock client is not initialized")
    
    if text_to_analyze in bedrock_cache and time.time() - bedrock_cache[text_to_analyze]['timestamp'] < CACHE_DURATION_SECONDS:
        print(">>> INFO: Returning response from cache.")
        return bedrock_cache[text_to_analyze]['plan'], bedrock_cache[text_to_analyze]['prompt']

    print(">>> INFO: Cache miss. Calling Bedrock API...")
    
    # --- PROMPT FINAL AVEC SCHÉMA DE DONNÉES INCLUS ---
    prompt = f"""
    You are an expert logistics data orchestrator. Your sole job is to parse a user's natural language instruction and convert it into a structured JSON action plan.

    **VERY IMPORTANT: You MUST use the exact field names provided in the DATA SCHEMA section below.** Do not invent field names.

    **DATA SCHEMA:**
    - The field for the carrier/supplier is `carrier_supplier`.
    - The field for the price/cost is `price`.
    - The field for origin is `node_origin_code`.
    - The field for destination is `node_destination_code`.
    - The field for equipment is `equipment_type`.
    - For broad geographical queries like a country, use the filter key `node_origin_country`.

    **CRITICAL JSON OUTPUT STRUCTURE:**
    The JSON object you return MUST have two root keys: `filters` and `changes`.
    1.  `filters`: An object containing the global criteria to select the rows. Use the field names from the SCHEMA.
    2.  `changes`: A LIST of objects, each defining a modification with `conditions` and an `action`.
        - `conditions`: Specific criteria for a change to apply (e.g., {{"equipment_type": "20ft"}}).
        - `action`: The calculation with `field` (must be `price`), `operator` ("ADD", "SUBTRACT", "SET", "MULTIPLY"), and `value`.
    
    ---
    User instruction to analyze: "{text_to_analyze}"
    ---
    Return ONLY the JSON action plan.
    """
    
    payload = {"anthropic_version": "bedrock-2023-05-31", "max_tokens": 4000, "messages": [{"role": "user", "content": [{"type": "text", "text": prompt}]}]}
    response = bedrock_client.invoke_model(body=json.dumps(payload), modelId=MODEL_ID)
    response_body = json.loads(response['body'].read())
    raw_response_text = response_body['content'][0]['text']
    
    try:
        start_index = raw_response_text.find('{')
        end_index = raw_response_text.rfind('}')
        if start_index != -1 and end_index != -1 and end_index > start_index:
            json_text = raw_response_text[start_index : end_index + 1]
            plan = json.loads(json_text)
        else:
            raise ValueError("No valid JSON object found in the AI response.")
    except (json.JSONDecodeError, ValueError) as e:
        error_message = f"AI returned a response that could not be parsed as JSON. Raw response: '{raw_response_text}'"
        print(f"ERROR: {error_message} - Details: {e}")
        raise ValueError(error_message)
    
    bedrock_cache[text_to_analyze] = { 'plan': plan, 'prompt': prompt, 'timestamp': time.time() }
    return plan, prompt

def _row_matches_filters(row, filters):
    """Fonction utilitaire pour vérifier si une ligne correspond à un set de filtres."""
    for key, value in filters.items():
        row_value = str(row.get(key, '')).lower()
        if isinstance(value, list):
            if row_value not in [str(v).lower() for v in value]:
                return False
        elif row_value != str(value).lower():
            return False
    return True

# ==============================================================================
# --- Endpoints de l'API Flask ---
# ==============================================================================

@app.route('/')
def root():
    return send_from_directory('.', 'index.html')

@app.route('/api/costs', methods=['GET'])
def get_costs():
    return jsonify(db_data)

@app.route('/api/execute_plan', methods=['POST'])
def execute_plan():
    global db_data
    plan = request.json.get('plan', {})
    if 'modifications' in plan:
        for change in plan['modifications']:
            row_id = change['original_row']['id']
            for i, row in enumerate(db_data):
                if row['id'] == row_id:
                    db_data[i] = change['changed_row']
                    break
    return jsonify({"status": "success", "updated_data": db_data})

@app.route('/api/process_text', methods=['POST'])
def process_text():
    try:
        text_content = request.json.get('text', '')
        if not text_content:
            return jsonify({"error": "Request must contain text."}), 400
        ai_plan, prompt_sent = analyze_text_with_bedrock(text_content)
        filters = ai_plan.get('filters', {})
        if 'node_origin_country' in filters:
            country = filters.pop('node_origin_country').lower()
            if country in GEOGRAPHIC_MAPPING:
                filters['node_origin_code'] = GEOGRAPHIC_MAPPING[country]
        matching_rows = [row for row in db_data if _row_matches_filters(row, filters)]
        rows_to_change = {}
        for change in ai_plan.get('changes', []):
            conditions = change.get('conditions', {})
            action = change.get('action', {})
            for row in matching_rows:
                if _row_matches_filters(row, conditions):
                    original_row = row.copy()
                    changed_row = rows_to_change.get(row['id'], {}).get('changed_row', row.copy())
                    op = action.get('operator', '').upper()
                    field, value = action.get('field'), action.get('value')
                    if field != 'price': continue # Sécurité : on n'autorise que la modification du prix
                    if op == 'ADD': changed_row[field] = changed_row.get(field, 0) + value
                    elif op == 'SUBTRACT': changed_row[field] = changed_row.get(field, 0) - value
                    elif op == 'MULTIPLY': changed_row[field] = round(changed_row.get(field, 0) * value, 2)
                    elif op == 'SET':
                        changed_row[field] = value
                        if 'currency' in action: changed_row['currency'] = action['currency']
                    rows_to_change[row['id']] = {"original_row": original_row, "changed_row": changed_row}
        proposals = list(rows_to_change.values())
        return jsonify({
            "proposals": proposals,
            "ai_analysis": {"prompt": prompt_sent, "plan": ai_plan, "extracted_text": text_content}
        })
    except Exception as e:
        print(f"ERROR in process_text: {e}")
        return jsonify({"error": f"I had trouble understanding that request. (Details: {str(e)})"}), 500

# ==============================================================================
# --- Démarrage de l'Application ---
# ==============================================================================

if __name__ == '__main__':
    app.run(debug=True, port=5001)