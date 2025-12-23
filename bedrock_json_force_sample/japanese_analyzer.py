import json
import boto3
from typing import Dict, Any

class JapaneseAnalyzer:
    def __init__(self, region_name: str = "us-east-1"):
        """
        Bedrock Converse APIを使用した日本語発話分析システム
        
        Args:
            region_name: AWS region (default: us-east-1)
        """
        self.bedrock_client = boto3.client("bedrock-runtime", region_name=region_name)
        self.model_id = "us.anthropic.claude-3-7-sonnet-20250219-v1:0"
        
    def _get_tool_config(self) -> Dict[str, Any]:
        """
        日本語発話分析用のツール設定を返す
        """
        return {
            "tools": [
                {
                    "toolSpec": {
                        "name": "japanese_speech_analyzer",
                        "description": "日本語の発話を詳細に分析して構造化されたデータを生成するツール",
                        "inputSchema": {
                            "json": {
                                "type": "object",
                                "properties": {
                                    "speech_analysis": {
                                        "type": "object",
                                        "properties": {
                                            "original_text": {
                                                "type": "string",
                                                "description": "入力された元の文章"
                                            },
                                            "language": {
                                                "type": "string",
                                                "description": "使用されている言語"
                                            },
                                            "character_types": {
                                                "type": "object",
                                                "properties": {
                                                    "hiragana": {
                                                        "type": "string",
                                                        "description": "文章中のひらがな部分"
                                                    },
                                                    "katakana": {
                                                        "type": "string", 
                                                        "description": "文章中のカタカナ部分"
                                                    },
                                                    "kanji": {
                                                        "type": "string",
                                                        "description": "文章中の漢字部分"
                                                    },
                                                    "alphanumeric": {
                                                        "type": "string",
                                                        "description": "文章中の英数字部分"
                                                    },
                                                    "symbols": {
                                                        "type": "string",
                                                        "description": "文章中の記号部分"
                                                    }
                                                },
                                                "required": ["hiragana", "katakana", "kanji", "alphanumeric", "symbols"]
                                            },
                                            "grammar_analysis": {
                                                "type": "object",
                                                "properties": {
                                                    "part_of_speech": {
                                                        "type": "string",
                                                        "description": "主要な品詞（名詞、動詞、形容詞、感動詞等）"
                                                    },
                                                    "stem": {
                                                        "type": "string",
                                                        "description": "単語の語幹部分"
                                                    },
                                                    "ending": {
                                                        "type": "string",
                                                        "description": "単語の語尾部分"
                                                    },
                                                    "inflection": {
                                                        "type": "string",
                                                        "description": "活用の種類や形"
                                                    }
                                                },
                                                "required": ["part_of_speech", "stem", "ending", "inflection"]
                                            },
                                            "meaning_usage": {
                                                "type": "object",
                                                "properties": {
                                                    "basic_meaning": {
                                                        "type": "string",
                                                        "description": "発話の基本的な意味"
                                                    },
                                                    "usage_context": {
                                                        "type": "string",
                                                        "description": "この発話が使われる典型的な場面"
                                                    },
                                                    "politeness_level": {
                                                        "type": "string",
                                                        "description": "敬語レベルや丁寧さの度合い"
                                                    },
                                                    "emotion": {
                                                        "type": "string",
                                                        "description": "発話に含まれる感情の種類"
                                                    }
                                                },
                                                "required": ["basic_meaning", "usage_context", "politeness_level", "emotion"]
                                            },
                                            "style_tone": {
                                                "type": "object",
                                                "properties": {
                                                    "writing_style": {
                                                        "type": "string",
                                                        "description": "文体の種類（口語体、文語体等）"
                                                    },
                                                    "keigo_level": {
                                                        "type": "string",
                                                        "description": "敬語の使用レベル"
                                                    },
                                                    "emotional_expression": {
                                                        "type": "string",
                                                        "description": "感情の表現方法や強度"
                                                    },
                                                    "formality": {
                                                        "type": "string",
                                                        "description": "フォーマルさの度合い"
                                                    }
                                                },
                                                "required": ["writing_style", "keigo_level", "emotional_expression", "formality"]
                                            },
                                            "text_structure": {
                                                "type": "object",
                                                "properties": {
                                                    "total_characters": {
                                                        "type": "integer",
                                                        "description": "文章全体の文字数"
                                                    },
                                                    "hiragana_count": {
                                                        "type": "integer",
                                                        "description": "ひらがなの文字数"
                                                    },
                                                    "symbol_count": {
                                                        "type": "integer",
                                                        "description": "記号の数"
                                                    },
                                                    "syllable_count": {
                                                        "type": "integer",
                                                        "description": "音節の数"
                                                    },
                                                    "mora_count": {
                                                        "type": "integer",
                                                        "description": "拍の数"
                                                    }
                                                },
                                                "required": ["total_characters", "hiragana_count", "symbol_count", "syllable_count", "mora_count"]
                                            },
                                            "communication_intent": {
                                                "type": "object",
                                                "properties": {
                                                    "main_purpose": {
                                                        "type": "string",
                                                        "description": "発話の主要な目的"
                                                    },
                                                    "expected_response": {
                                                        "type": "string",
                                                        "description": "発話者が期待する相手の反応"
                                                    },
                                                    "conversation_starter": {
                                                        "type": "boolean",
                                                        "description": "会話を開始する意図があるか"
                                                    },
                                                    "intimacy_expression": {
                                                        "type": "boolean",
                                                        "description": "親近感を表現する意図があるか"
                                                    }
                                                },
                                                "required": ["main_purpose", "expected_response", "conversation_starter", "intimacy_expression"]
                                            }
                                        },
                                        "required": ["original_text", "language", "character_types", "grammar_analysis", "meaning_usage", "style_tone", "text_structure", "communication_intent"]
                                    }
                                },
                                "required": ["speech_analysis"]
                            }
                        }
                    }
                }
            ],
            "toolChoice": {
                'tool': {
                    'name': 'japanese_speech_analyzer'
                }
            }
        }
    
    def analyze(self, text: str) -> Dict[str, Any]:
        """
        日本語のテキストを分析して構造化されたデータを返す
        
        Args:
            text: 分析対象の日本語テキスト
            
        Returns:
            分析結果のJSONデータ
        """
        conversation = [
            {
                "role": "user",
                "content": [{"text": f"次の日本語を詳細に分析してください: {text}"}],
            }
        ]
        
        inference_config = {
            "maxTokens": 2048,
            "temperature": 0.1,
            "topP": 0.9
        }
        
        tool_config = self._get_tool_config()
        
        try:
            response = self.bedrock_client.converse(
                modelId=self.model_id,
                messages=conversation,
                inferenceConfig=inference_config,
                toolConfig=tool_config,
            )
            
            # ツールの入力から結果を取得
            tool_input = response["output"]["message"]["content"][0]["toolUse"]["input"]
            return tool_input
            
        except Exception as e:
            return {"error": f"Analysis failed: {str(e)}"}

    def _convert_to_japanese_format(self, english_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        英語キーのJSONを日本語フォーマットに変換する
        
        Args:
            english_result: 英語キーの分析結果
            
        Returns:
            日本語フォーマットの分析結果
        """
        if "error" in english_result:
            return english_result
            
        speech_analysis = english_result.get("speech_analysis", {})
        
        return {
            "発話分析": {
                "原文": speech_analysis.get("original_text", ""),
                "言語": speech_analysis.get("language", ""),
                "文字種別": {
                    "ひらがな": speech_analysis.get("character_types", {}).get("hiragana", ""),
                    "カタカナ": speech_analysis.get("character_types", {}).get("katakana", ""),
                    "漢字": speech_analysis.get("character_types", {}).get("kanji", ""),
                    "英数字": speech_analysis.get("character_types", {}).get("alphanumeric", ""),
                    "記号": speech_analysis.get("character_types", {}).get("symbols", "")
                },
                "文法分析": {
                    "品詞": speech_analysis.get("grammar_analysis", {}).get("part_of_speech", ""),
                    "語幹": speech_analysis.get("grammar_analysis", {}).get("stem", ""),
                    "語尾": speech_analysis.get("grammar_analysis", {}).get("ending", ""),
                    "活用": speech_analysis.get("grammar_analysis", {}).get("inflection", "")
                },
                "意味・用途": {
                    "基本的意味": speech_analysis.get("meaning_usage", {}).get("basic_meaning", ""),
                    "使用場面": speech_analysis.get("meaning_usage", {}).get("usage_context", ""),
                    "丁寧度": speech_analysis.get("meaning_usage", {}).get("politeness_level", ""),
                    "感情": speech_analysis.get("meaning_usage", {}).get("emotion", "")
                },
                "文体・トーン": {
                    "文体": speech_analysis.get("style_tone", {}).get("writing_style", ""),
                    "敬語レベル": speech_analysis.get("style_tone", {}).get("keigo_level", ""),
                    "感情表現": speech_analysis.get("style_tone", {}).get("emotional_expression", ""),
                    "フォーマル度": speech_analysis.get("style_tone", {}).get("formality", "")
                },
                "文字数・構造": {
                    "総文字数": speech_analysis.get("text_structure", {}).get("total_characters", 0),
                    "ひらがな文字数": speech_analysis.get("text_structure", {}).get("hiragana_count", 0),
                    "記号数": speech_analysis.get("text_structure", {}).get("symbol_count", 0),
                    "音節数": speech_analysis.get("text_structure", {}).get("syllable_count", 0),
                    "拍数": speech_analysis.get("text_structure", {}).get("mora_count", 0)
                },
                "コミュニケーション意図": {
                    "主目的": speech_analysis.get("communication_intent", {}).get("main_purpose", ""),
                    "期待する反応": speech_analysis.get("communication_intent", {}).get("expected_response", ""),
                    "会話開始": speech_analysis.get("communication_intent", {}).get("conversation_starter", False),
                    "親近感表現": speech_analysis.get("communication_intent", {}).get("intimacy_expression", False)
                }
            }
        }

    def analyze_japanese_format(self, text: str) -> Dict[str, Any]:
        """
        日本語のテキストを分析して日本語フォーマットで結果を返す
        
        Args:
            text: 分析対象の日本語テキスト
            
        Returns:
            日本語フォーマットの分析結果
        """
        english_result = self.analyze(text)
        return self._convert_to_japanese_format(english_result)

    def analyze_and_print(self, text: str) -> None:
        """
        テキストを分析して結果を整形して出力する（日本語フォーマット）
        
        Args:
            text: 分析対象の日本語テキスト
        """
        result = self.analyze_japanese_format(text)
        print(json.dumps(result, ensure_ascii=False, indent=2))

def main():
    """
    サンプル実行
    """
    analyzer = JapaneseAnalyzer()
    
    # サンプルテキスト
    sample_texts = [
        "こんにちは！",
        "ありがとうございます。",
        "お疲れ様でした",
        "よろしくお願いします！"
    ]
    
    for text in sample_texts:
        print(f"\n{'='*50}")
        print(f"分析対象: {text}")
        print('='*50)
        analyzer.analyze_and_print(text)

if __name__ == "__main__":
    main()