public class FibonacciBruteForce {
    public static int getFibonacci(int n) {
        // Base cases: F(0) = 0, F(1) = 1
        if (n <= 1) {
            return n;
        }
        
        // Recursive step: The "Brute Force" calculation
        return getFibonacci(n - 1) + getFibonacci(n - 2);
    }

    public static void main(String[] args) {
        int n = 10; // Try changing this to 50 and see how long it takes!
        System.out.println("The " + n + "th Fibonacci number is: " + getFibonacci(n));
    }
}