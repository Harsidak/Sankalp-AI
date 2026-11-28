package com.util;

import java.util.Scanner;

public class Input {
    private static Scanner scanner = new Scanner(System.in);

    public static String text(String question) {
        System.out.print(question);
        if (!scanner.hasNextLine()) {
            return "0";
        }
        return scanner.nextLine().trim();
    }

    // Keeps asking until the user types a whole number.
    public static int number(String question) {
        while (true) {
            String line = text(question);
            try {
                return Integer.parseInt(line);
            } catch (NumberFormatException e) {
                System.out.println("Please type a number.");
            }
        }
    }
}
