import visualizer
import traceback

try:
    visualizer.main()
except Exception as e:
    print(f"Caught exception: {e}")
    traceback.print_exc()
