import json

class JSONReporter:
    @staticmethod
    def generate(result):
        return json.dumps(result, indent=2, ensure_ascii=False)
