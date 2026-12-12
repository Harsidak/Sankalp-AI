package com.dao;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;

public class ReportDao {
    private final Connection con;

    public ReportDao(Connection con) {
        this.con = con;
    }

    public void print(int userId) throws SQLException {
        double overallMood = printLast30Days(userId);
        printMoodPerHabit(userId, overallMood);
        printEntriesThisMonth(userId);
    }

    private double printLast30Days(int userId) throws SQLException {
        String sql = "SELECT COUNT(*) AS days, AVG(mood) AS avg_mood, AVG(energy) AS avg_energy FROM checkins "
                + "WHERE user_id = ? AND checkin_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)";
        try (PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, userId);
            try (ResultSet rs = ps.executeQuery()) {
                rs.next();
                System.out.println("--- Last 30 days ---");
                System.out.printf("Check-ins: %d   Average mood: %.2f   Average energy: %.2f%n",
                        rs.getInt("days"), rs.getDouble("avg_mood"), rs.getDouble("avg_energy"));
                return rs.getDouble("avg_mood");
            }
        }
    }

    // Joins each habit's log days to the check-in of the same day.
    private void printMoodPerHabit(int userId, double overallMood) throws SQLException {
        String sql = "SELECT h.name, COUNT(*) AS times, AVG(c.mood) AS avg_mood "
                + "FROM habits h "
                + "JOIN habit_logs l ON l.habit_id = h.id "
                + "JOIN checkins c ON c.user_id = h.user_id AND c.checkin_date = l.done_date "
                + "WHERE h.user_id = ? GROUP BY h.id, h.name ORDER BY avg_mood DESC";
        try (PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, userId);
            try (ResultSet rs = ps.executeQuery()) {
                System.out.printf("%n--- Average mood on days you did each habit (overall: %.2f) ---%n", overallMood);
                while (rs.next()) {
                    System.out.printf("%-20s %2d times   mood %.2f%n", rs.getString("name"), rs.getInt("times"),
                            rs.getDouble("avg_mood"));
                }
            }
        }
    }

    private void printEntriesThisMonth(int userId) throws SQLException {
        String sql = "SELECT COUNT(*) FROM journal WHERE user_id = ? "
                + "AND YEAR(created_at) = YEAR(CURDATE()) AND MONTH(created_at) = MONTH(CURDATE())";
        try (PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, userId);
            try (ResultSet rs = ps.executeQuery()) {
                rs.next();
                System.out.println();
                System.out.println("Journal entries this month: " + rs.getInt(1));
            }
        }
    }
}
