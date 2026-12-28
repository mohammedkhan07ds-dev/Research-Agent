class WorkflowStageError(RuntimeError):
    """Identify the workflow node without putting provider text in the error."""

    def __init__(self, stage):
        self.stage = stage
        super().__init__(f'Multi-Agent stage failed: {stage}')
