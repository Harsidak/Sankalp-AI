package com.dao;

import com.model.Habit;
import com.util.AppException;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;

public class HabitDao {
    private final Connection con;

    public HabitDao(Connection con) {
        this.con = con;
    }

    public void add(int userId, String name) throws SQLException {
        try (PreparedStatement ps = con.prepareStatement("INSERT INTO habits (user_id, name) VALUES (?, ?)")) {
            ps.setInt(1, userId);
            ps.setString(2, name);
            ps.executeUpdate();
        }
    }

    public void delete(int userId, int habitId) throws SQLException, AppException {
        try (PreparedStatement ps = con.prepareStatement("DELETE FROM habits WHERE id = ? AND user_id = ?")) {
            ps.setInt(1, habitId);
            ps.setInt(2, userId);
            if (ps.executeUpdate() == 0) {
                throw new AppException("You have no habit with that number.");
            }
        }
    }

    public ArrayList<Habit> list(int userId) throws SQLException {
        ArrayList<Habit> list = new ArrayList<>();
        try (PreparedStatement ps = con.prepareStatement("SELECT id, name FROM habits WHERE user_id = ? ORDER BY id")) {
            ps.setInt(1, userId);
            try (ResultSet rs = ps.executeQuery()) {
                while (rs.next()) {
                    list.add(new Habit(rs.getInt("id"), rs.getString("name")));
                }
            }
        }
        for (Habit habit : list) {
            habit.setDoneToday(isDone(habit.getId(), 0));
            habit.setStreak(streak(habit.getId()));
        }
        return list;
    }

    // Done means a habit_logs row exists for today, so ticking inserts it and unticking deletes it.
    public boolean toggleToday(int userId, int habitId) throws SQLException, AppException {
        if (!owns(userId, habitId)) {
            throw new AppException("You have no habit with that number.");
        }
        boolean wasDone = isDone(habitId, 0);
        String sql = wasDone
                ? "DELETE FROM habit_logs WHERE habit_id = ? AND done_date = CURDATE()"
                : "INSERT INTO habit_logs (habit_id, done_date) VALUES (?, CURDATE())";
        try (PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, habitId);
            ps.executeUpdate();
        }
        return !wasDone;
    }

    private boolean owns(int userId, int habitId) throws SQLException {
        try (PreparedStatement ps = con.prepareStatement("SELECT 1 FROM habits WHERE id = ? AND user_id = ?")) {
            ps.setInt(1, habitId);
            ps.setInt(2, userId);
            try (ResultSet rs = ps.executeQuery()) {
                return rs.next();
            }
        }
    }

    private boolean isDone(int habitId, int daysAgo) throws SQLException {
        String sql = "SELECT 1 FROM habit_logs WHERE habit_id = ? AND done_date = DATE_SUB(CURDATE(), INTERVAL ? DAY)";
        try (PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, habitId);
            ps.setInt(2, daysAgo);
            try (ResultSet rs = ps.executeQuery()) {
                return rs.next();
            }
        }
    }

    // Counts back from today, or from yesterday if today is not ticked yet.
    private int streak(int habitId) throws SQLException {
        int start = isDone(habitId, 0) ? 0 : 1;
        int count = 0;
        while (isDone(habitId, start + count)) {
            count++;
        }
        return count;
    }
}
