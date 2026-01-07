
from abc import ABC, abstractmethod


class BaseBayesOptimizer(ABC):

    def __init__(self, model_class, param_space, cv=5):
        self.model_class = model_class
        self.param_space = param_space
        self.cv = cv

    @abstractmethod
    def optimize(self, X, y):
        pass
