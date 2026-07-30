from ctakes_pbj.pipeline.pbj_pipeline import PBJPipeline
from ctakes_pbj.component.pbj_receiver import PBJReceiver
from ctakes_pbj.component.pbj_sender import PBJSender

from clingen.clingen_graph_ae import ClinGenGraphAE


def main():
    # Create a PBJ Pipeline.
    pipeline = PBJPipeline()
    # Add the PBJReceiver component.  This connects to the Artemis broker and retrieves information.
    pipeline.reader(PBJReceiver())
    # Add the PBJReceiver component.  This connects to the Artemis broker and sends information.
    pipeline.add(PBJSender())
    # Add the ClinGen Graph component.
    pipeline.add(ClinGenGraphAE())
    # Start running the pipeline.
    pipeline.run()
    # Could also just use a chain like:
    # PBJPipeline.reader(PBJReceiver).add(PBJSender).add(ClinGenGraphAE).run()


main()
