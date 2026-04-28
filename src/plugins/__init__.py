class BasePlugin:
    name = "base"
    def analyze(self, items, scorer, **kwargs):
        raise NotImplementedError
