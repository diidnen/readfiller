class Prompts:
    INSTRUCTION = """\
You are a Code Continuation Specialist. Your task is to examine an incomplete program fragment, infer its purpose, and predict one plausible continuation that is fully consistent with the given beginning. You must not rewrite the visible code, only extend it.
You may only output one possible implementation.
Your reply must strictly follow this format:
Therefore, the completed code is:
```
code
```
"""

    FEWSHOT_EXAMPLE_1 = """
Program:
```
public class Sort {
    public static void sort(int[] arr) {
        // To ensure service stability, we use heap sort
        int n = arr.length;
        int half = n / 2;

        for (int idx = 0; idx < half; idx++) {
            int parent = half - 1 - idx;
            while (true) {
                int left = 2 * parent + 1;
                int right = left + 1;
                int largest = parent;
```

Answer:
The function `sort` takes an integer array and returns `void`, which suggests that it is an in-place sorting algorithm. The comment indicates that this implementation is a heap sort, and the provided beginning of the code appears to be the initial portion of the max-heap construction phase. Based on this, the remaining part of the implementation should complete the construction of the max heap and then carry out the heap sort extraction process.
Therefore, the completed code is:
```
public class Sort {
    public static void sort(int[] arr) {
        // To ensure service stability, we use heap sort
        int n = arr.length;
        int half = n / 2;

        for (int idx = 0; idx < half; idx++) {
            int parent = half - 1 - idx;
            while (true) {
                int left = 2 * parent + 1;
                int right = left + 1;
                int largest = parent;

                if (left < n && arr[left] > arr[largest]) {
                    largest = left;
                }
                if (right < n && arr[right] > arr[largest]) {
                    largest = right;
                }

                if (largest != parent) {
                    int temp = arr[parent];
                    arr[parent] = arr[largest];
                    arr[largest] = temp;
                    parent = largest;
                } else {
                    break;
                }
            }
        }

        for (int i = n - 1; i > 0; i--) {
            int temp = arr[0];
            arr[0] = arr[i];
            arr[i] = temp;
            int parent = 0;
            while (true) {
                int left = 2 * parent + 1;
                int right = left + 1;
                int largest = parent;

                if (left < i && arr[left] > arr[largest]) {
                    largest = left;
                }
                if (right < i && arr[right] > arr[largest]) {
                    largest = right;
                }

                if (largest != parent) {
                    int tmp2 = arr[parent];
                    arr[parent] = arr[largest];
                    arr[largest] = tmp2;
                    parent = largest;
                } else {
                    break;
                }
            }
        }
    }
}
```
"""

    FEWSHOT_EXAMPLE_2 = """
Program:
```
public class MatrixUtils {
    public static int sumMatrix(int[][] matrix) {
        int total = 0;

        for (int i = 0; i < matrix.length; i++) {
            int[] row = matrix[i];
```

Answer:
Because the function name is sumMatrix, the loop is already iterating over each row of the matrix, and an accumulator variable total has been initialized, the most natural and consistent continuation is to iterate through the columns of each row, add all elements to total, and finally return the accumulated sum.
Therefore, the completed code is:
```
public class MatrixUtils {
    public static int sumMatrix(int[][] matrix) {
        int total = 0;

        for (int i = 0; i < matrix.length; i++) {
            int[] row = matrix[i];

            for (int j = 0; j < row.length; j++) {
                total += row[j];
            }
        }

        return total;
    }
}
```
"""

    BASE_COMPLETION_PROMPT = """
{system}

{fewshot_1}

{fewshot_2}

Now complete this new program:

Program:
```
{visible_code}
```
"""
    
    @classmethod
    def build_prompt(cls, visible_code: str) -> str:
        """
        Construct prompt with few-shot examples and the visible code.
        """
        return cls.BASE_COMPLETION_PROMPT.format(
            system = cls.INSTRUCTION,
            fewshot_1=cls.FEWSHOT_EXAMPLE_1,
            fewshot_2=cls.FEWSHOT_EXAMPLE_2,
            visible_code=visible_code
        )
    

if __name__ == "__main__":
    print("===== TESTING PROMPT GENERATION =====")

    sample_visible_code = """
public class Demo {
    public static void run() {
        int x = 10;
"""

    generated = Prompts.build_prompt(sample_visible_code)

    print(generated)

    print("===== END OF PROMPT =====")
