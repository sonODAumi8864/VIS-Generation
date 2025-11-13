from unittest import mock
from analyze import analyze_dataframe
from flask import Flask, jsonify, request
from flask_cors import CORS
import random
from openai import OpenAI
import pandas as pd
import os
import json
import re
import time
import chardet
from generateMock import generate_mock
from graph_helper import stream_graph_updates

app = Flask(__name__)
#
# 启用CORS，允许所有源访问（或你可以指定特定的源）
CORS(app)

# 修复：使用跨平台路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
CASE_EXPERIENCE_FOLDER = os.path.join(BASE_DIR, 'caseExperience')

# 确保目录存在
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(CASE_EXPERIENCE_FOLDER, exist_ok=True)

MOCK = True

responses = [
    "你好，我是智能助手。",
    "你今天过得怎么样？",
    "今天天气真不错！",
    "我可以帮助你进行数据分析。",
    "你还需要其他帮助吗？",
    "这是一个有趣的问题，让我来思考一下。",
    "你的问题很有挑战性！",
    "我认为我们可以继续讨论这个话题。",
]
API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(
    # This is the default and can be omitted
    api_key=API_KEY
)
ROUND = 0


@app.route('/chat', methods=['POST'])
def chat():
    global ROUND
    if (MOCK):
        time.sleep(2)
        # 修复：使用跨平台路径
        file_path = os.path.join(CASE_EXPERIENCE_FOLDER, "formatted_fantine_two_hops_data.json")
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                data_dict = json.load(file)
        except FileNotFoundError:
            print(f"文件不存在: {file_path}")
            return jsonify({'error': '数据文件不存在'}), 404
            
        graph_data = json.dumps(data_dict, ensure_ascii=False, indent=4)
        reply = """Fantine has connections with many characters that are within two hops, most of whom seem to be in her social circle or from her past life. I have drawn a force direct graph of these characters."""
        recommendation = ["""Which characters are connected to Javert?""",
                          "Which characters have relationships with both Fantine and Valjean?", "FINISH"]
        graphs_grammar = [
            {
                "name": 'ArcDiagram',
                "description": '人物关系图',
                "title": "Force Direct Chart of Characters' Relationship",
                "id": '111',
                "meta": {
                    "width": '95%',
                    "height": '95%',
                    "left": '3%',
                    "top": '3%',
                },
                "interactionType": 'filter_01',
                "interactionKey": 'id',
                "allowedInteractionType": 'filter_02',
                "tooltip": {
                    "open": True,
                    "text": 'The assist to turnover ratio of {x} is {y}.',
                },
            },
            {
                "name": 'ForceDirect',
                "description": '人物关系图',
                "title": "Force Direct Chart of Characters' Relationship",
                "id": '222',
                "meta": {
                    "width": '95%',
                    "height": '95%',
                    "left": '3%',
                    "top": '3%',
                },
                "interactionType": 'filter_01',
                "interactionKey": 'id',
                "allowedInteractionType": 'filter_02',
                "tooltip": {
                    "open": True,
                    "text": 'The assist to turnover ratio of {x} is {y}.',
                },
            },
        ]
        graph_layout = [{
            "id": "111",
            "meta": {
                "width": '45%',
                "height": '90%',
                "left": '2%',
                "top": '5%',
            },
        },
            {
            "id": "222",
            "meta": {
                "width": '45%',
                "height": '90%',
                "left": '50%',
                "top": '5%',
            },
        }
        ]

        return jsonify({
            'role': 'system',
            'status': '成功',
            'graph_data': graph_data,
            'reply': reply,
            'graphs_grammar': graphs_grammar,
            "recommendation": recommendation,
            "graph_layout": graph_layout
        })

    user_input = request.json.get("message", "")
    file_path = request.json.get("filePath", "")
    cur_graphs = request.json.get("graphConfig", "")
    if not isinstance(cur_graphs, str):
        cur_graphs = json.dumps(cur_graphs)
    file_path = os.path.join(UPLOAD_FOLDER, file_path)
    res = stream_graph_updates(
        user_input+". Don't use Scatter plot. Preserve an existing view.", file_path, cur_graphs)
    content_dict = res
    graph_data = content_dict.get('middle_dataframe', [])
    reply = content_dict.get('reply', 'No reply provided')
    graphs_grammar = content_dict.get(
        'graphs_grammar', [])
    recommendation = content_dict.get(
        'recommendation', [])
    graph_layout = content_dict.get(
        'graph_layout', [])
    converted_graph_layout = [
        {
            "id": layout.id,
            "description": layout.description,
            "meta": {
                "width": layout.meta.width,
                "height": layout.meta.height,
                "left": layout.meta.left,
                "top": layout.meta.top
            }
        }
        for layout in graph_layout
    ]

    return jsonify({
        'role': 'system',
        'status': '成功',
        'graph_data': graph_data,
        'reply': reply,
        'graphs_grammar': graphs_grammar,
        "recommendation": recommendation,
        "graph_layout": converted_graph_layout
    })


import chardet

@app.route('/preview', methods=['POST'])
def preview_file():
    print("previewpreviewpreviewpreviewpreview")
    if 'file' not in request.files:
        return jsonify({'error': '没有文件'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400

    try:
        if file.filename.endswith('.csv'):
            # 读取文件内容进行编码检测
            file_content = file.read()
            file.stream.seek(0)  # 重置指针
            
            # 检测编码
            try:
                detected = chardet.detect(file_content)
                encoding = detected.get('encoding', 'utf-8')
                confidence = detected.get('confidence', 0)
                print(f"检测到编码: {encoding} (置信度: {confidence:.2f})")
                
                # 如果置信度低，尝试常见编码
                if confidence < 0.7:
                    encodings = ['utf-8', 'latin-1', 'cp1252', 'gbk']
                    for enc in encodings:
                        try:
                            file.stream.seek(0)
                            df = pd.read_csv(file, encoding=enc)
                            encoding = enc
                            break
                        except UnicodeDecodeError:
                            continue
                    else:
                        return jsonify({'error': '无法识别CSV文件的编码'}), 400
                else:
                    # 使用检测到的编码
                    file.stream.seek(0)
                    df = pd.read_csv(file, encoding=encoding)
                    
            except Exception as detect_error:
                # 如果检测失败，回退到尝试常见编码
                encodings = ['utf-8', 'latin-1', 'cp1252']
                for encoding in encodings:
                    try:
                        file.stream.seek(0)
                        df = pd.read_csv(file, encoding=encoding)
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    return jsonify({'error': '无法读取CSV文件，编码不被支持'}), 400
                    
        elif file.filename.endswith(('.xls', '.xlsx')):
            df = pd.read_excel(file)
        else:
            return jsonify({'error': '不支持的文件类型'}), 415

        # 将DataFrame转换为JSON列表
        json_data = df.to_dict(orient='records')

        return jsonify(json_data), 200
        
    except Exception as e:
        return jsonify({'error': f'处理文件失败: {str(e)}'}), 500


@app.route('/upload', methods=['POST'])
def upload_file():
    global ROUND
    if (MOCK):
        time.sleep(2)
        # 修复：使用跨平台路径
        file_path = os.path.join(CASE_EXPERIENCE_FOLDER, "formatted_data.json")
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                data_dict = json.load(file)
        except FileNotFoundError:
            print(f"文件不存在: {file_path}")
            # 返回一个模拟响应，避免完全失败
            return jsonify({
                'role': 'system',
                'status': '成功',
                'graph_data': "[]",
                'reply': "数据文件不存在，但文件上传成功",
                'graphs_grammar': [],
                "recommendation": ["请检查数据文件", "FINISH"],
                "graph_layout": []
            })
            
        graph_data = json.dumps(data_dict, ensure_ascii=False, indent=4)
        reply = """This data seems to compile the characters from 'Les Misérables' and their relationships. I have plotted a network graph of these characters and their interactions."""
        recommendation = ["""Which characters are connected to Fantine?""",
                          """What does it mean when characters belong to the same category?""", "FINISH"]
        graphs_grammar = [
            {
                "name": 'ArcDiagram',
                "description": '人物关系图',
                "title": "Force Direct Chart of Characters' Relationship",
                "id": '111',
                "meta": {
                    "width": '95%',
                    "height": '95%',
                    "left": '3%',
                    "top": '3%',
                },
                "interactionType": 'filter_01',
                "interactionKey": 'id',
                "allowedInteractionType": 'filter_02',
                "tooltip": {
                    "open": True,
                    "text": 'The assist to turnover ratio of {x} is {y}.',
                },
            },
        ]
        graph_layout = [{
            "id": "111",
            "meta": {
                "width": '95%',
                "height": '95%',
                "left": '3%',
                "top": '3%',
            },
        }
        ]

        return jsonify({
            'role': 'system',
            'status': '成功',
            'graph_data': graph_data,
            'reply': reply,
            'graphs_grammar': graphs_grammar,
            "recommendation": recommendation,
            "graph_layout": graph_layout
        })

    if 'file' not in request.files:
        return jsonify({'error': '没有文件'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    file_path = request.form.get('filePath')
    file_path = os.path.join(UPLOAD_FOLDER, file_path)
    
    # 确保上传目录存在
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    file.save(file_path)
    
    user_input = "I have uploaded the file, please describe the data yourself, mine some potential insights, and visualise them. Please just use Scatter ang give me one plot."
    cur_graphs = "[]"

    res = stream_graph_updates(user_input, file_path, cur_graphs)
    print("resresresresresresresresresresresresresresres")

    content_dict = res
    graph_data = content_dict.get('middle_dataframe', [])
    reply = content_dict.get('reply', 'No reply provided')
    graphs_grammar = content_dict.get(
        'graphs_grammar', [])
    recommendation = content_dict.get(
        'recommendation', [])
    graph_layout = content_dict.get(
        'graph_layout', [])
    
    converted_graph_layout = [
        {
            "id": layout.id,
            "description": layout.description,
            "meta": {
                "width": layout.meta.width,
                "height": layout.meta.height,
                "left": layout.meta.left,
                "top": layout.meta.top
            }
        }
        for layout in graph_layout
    ]
    print({
        'role': 'system',
        'status': '成功',
        'reply': reply,
        'graphs_grammar': graphs_grammar,
        "recommendation": recommendation,
        "graph_layout": converted_graph_layout
    })

    return jsonify({
        'role': 'system',
        'status': '成功',
        'graph_data': graph_data,
        'reply': reply,  # string
        'graphs_grammar': graphs_grammar,  # dict[]
        "recommendation": recommendation,  # str[]
        "graph_layout": converted_graph_layout  # dict[]
    })



@app.route('/save_layout', methods=['POST'])
def save_layout():
    """保存用户调整后的布局配置"""
    data = request.json
    session_id = data.get("session_id")
    layout_config = data.get("layout_config")
    chart_configs = data.get("chart_configs")
    
    if not session_id or not layout_config:
        return jsonify({'error': '缺少必要参数'}), 400
    
    # 保存到数据库或文件
    save_user_layout(session_id, layout_config, chart_configs)
    
    return jsonify({'status': '布局保存成功'})

@app.route('/load_layout', methods=['POST'])
def load_layout():
    """加载用户保存的布局配置"""
    data = request.json
    session_id = data.get("session_id")
    
    if not session_id:
        return jsonify({'error': '缺少会话ID'}), 400
    
    # 从存储加载布局
    layout_data = load_user_layout(session_id)
    
    if layout_data:
        return jsonify({
            'status': '成功',
            'layout_config': layout_data.get('layout_config'),
            'chart_configs': layout_data.get('chart_configs')
        })
    else:
        return jsonify({'status': '未找到保存的布局'})

def save_user_layout(session_id, layout_config, chart_configs):
    """保存用户布局到文件"""
    import json
    from datetime import datetime
    
    layout_data = {
        'session_id': session_id,
        'layout_config': layout_config,
        'chart_configs': chart_configs,
        'saved_time': datetime.now().isoformat(),
        'version': '1.0'
    }
    
    # 保存到文件（可改为数据库）
    filename = f"./user_layouts/{session_id}_layout.json"
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(layout_data, f, ensure_ascii=False, indent=2)

def load_user_layout(session_id):
    """从文件加载用户布局"""
    filename = f"./user_layouts/{session_id}_layout.json"
    
    if os.path.exists(filename):
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None

if __name__ == '__main__':
    app.run(debug=True)