-- =============================================================================
-- Fitness Trainer Booking System (FTBS) - MySQL Database Schema
-- =============================================================================
--
-- ENTITY-RELATIONSHIP (ER) DIAGRAM OVERVIEW:
--
--   +------------------+       1:1       +---------------------+
--   |      users       |<----------------|      trainers       |
--   |------------------|                 |---------------------|
--   | PK id            |                 | PK id               |
--   | UQ email         |                 | FK user_id (UQ)     |
--   |    role          |                 |    specialization   |
--   +------------------+                 |    verification_st  |
--      |         |                       +---------------------+
--      | 1:N     | 1:N                     | 1:N            | 1:N
--      |         v                         v                |
--      |   +------------+          +--------------------+   |
--      |   | complaints |          | availability_slots |   |
--      |   +------------+          +--------------------+   |
--      |     | N:1 (optional)                 | 1:1 (slot)  |
--      v     v                                v             |
--   +--------------------------------------------------+    |
--   |                     bookings                     |<---+
--   |--------------------------------------------------|
--   | PK id | UQ booking_code | FK user_id, trainer_id |
--   | FK slot_id | booking_date, start_time, end_time  |
--   +--------------------------------------------------+
--      | 1:1                | 1:1              | 1:N
--      v                    v                  v
--   +----------+      +----------+      +---------------+
--   | payments |      | reviews  |      | notifications |
--   +----------+      +----------+      +---------------+
--   | FK       |      | FK       |      | FK user_id    |
--   | booking_id(UQ)  | booking_id(UQ)  | FK booking_id |
--   +----------+      +----------+      +---------------+
--
-- =============================================================================

CREATE DATABASE IF NOT EXISTS ftbs_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE ftbs_db;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS complaints;
DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS availability_slots;
DROP TABLE IF EXISTS trainers;
DROP TABLE IF EXISTS users;
SET FOREIGN_KEY_CHECKS = 1;

-- 1. Users table (User, Trainer, Admin accounts)
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(180) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    profile_bio TEXT NULL,
    fitness_goal VARCHAR(160) NULL,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT chk_users_role CHECK (role IN ('user', 'trainer', 'admin'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_users_role ON users (role);
CREATE INDEX idx_users_active ON users (is_active);

-- 2. Trainers profile table (1:1 extension of users where role = 'trainer')
CREATE TABLE trainers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    specialization VARCHAR(50) NOT NULL,
    qualifications TEXT NOT NULL,
    certifications TEXT NULL,
    experience_years INT NOT NULL DEFAULT 0,
    session_fee DECIMAL(10, 2) NOT NULL,
    training_mode VARCHAR(20) NOT NULL DEFAULT 'Both',
    bio TEXT NULL,
    photo_url VARCHAR(500) NULL,
    location VARCHAR(150) NULL,
    verification_status VARCHAR(20) NOT NULL DEFAULT 'Pending',
    rating_avg DECIMAL(3, 2) NOT NULL DEFAULT 0.00,
    review_count INT NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    CONSTRAINT uq_trainers_user UNIQUE (user_id),
    CONSTRAINT fk_trainers_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT chk_trainers_spec CHECK (specialization IN ('Yoga', 'Weight Loss', 'Cardio', 'Muscle Building', 'Other')),
    CONSTRAINT chk_trainers_mode CHECK (training_mode IN ('Online', 'In-person', 'Both')),
    CONSTRAINT chk_trainers_status CHECK (verification_status IN ('Pending', 'Verified', 'Rejected')),
    CONSTRAINT chk_trainers_fee CHECK (session_fee >= 0),
    CONSTRAINT chk_trainers_exp CHECK (experience_years >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_trainers_spec ON trainers (specialization);
CREATE INDEX idx_trainers_mode ON trainers (training_mode);
CREATE INDEX idx_trainers_fee ON trainers (session_fee);
CREATE INDEX idx_trainers_verification ON trainers (verification_status);
CREATE INDEX idx_trainers_rating ON trainers (rating_avg);

-- 3. Availability Slots table
CREATE TABLE availability_slots (
    id INT AUTO_INCREMENT PRIMARY KEY,
    trainer_id INT NOT NULL,
    slot_date VARCHAR(10) NOT NULL,
    start_time VARCHAR(5) NOT NULL,
    end_time VARCHAR(5) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Available',
    created_at VARCHAR(32) NOT NULL,
    CONSTRAINT fk_slots_trainer FOREIGN KEY (trainer_id) REFERENCES trainers (id) ON DELETE CASCADE,
    CONSTRAINT uq_trainer_slot UNIQUE (trainer_id, slot_date, start_time, end_time),
    CONSTRAINT chk_slots_status CHECK (status IN ('Available', 'Booked', 'Blocked'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_slots_trainer_date ON availability_slots (trainer_id, slot_date, status);

-- 4. Bookings table
CREATE TABLE bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_code VARCHAR(32) NOT NULL,
    user_id INT NOT NULL,
    trainer_id INT NOT NULL,
    slot_id INT NULL,
    booking_date VARCHAR(10) NOT NULL,
    start_time VARCHAR(5) NOT NULL,
    end_time VARCHAR(5) NOT NULL,
    training_mode VARCHAR(20) NOT NULL DEFAULT 'Online',
    status VARCHAR(20) NOT NULL DEFAULT 'Confirmed',
    session_fee DECIMAL(10, 2) NOT NULL,
    notes TEXT NULL,
    cancellation_reason TEXT NULL,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    CONSTRAINT uq_bookings_code UNIQUE (booking_code),
    CONSTRAINT fk_bookings_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_bookings_trainer FOREIGN KEY (trainer_id) REFERENCES trainers (id) ON DELETE CASCADE,
    CONSTRAINT fk_bookings_slot FOREIGN KEY (slot_id) REFERENCES availability_slots (id) ON DELETE SET NULL,
    CONSTRAINT chk_bookings_mode CHECK (training_mode IN ('Online', 'In-person')),
    CONSTRAINT chk_bookings_status CHECK (status IN ('Confirmed', 'Cancelled', 'Rescheduled', 'Completed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_bookings_user ON bookings (user_id, status);
CREATE INDEX idx_bookings_trainer_dt ON bookings (trainer_id, booking_date, status);
CREATE INDEX idx_bookings_date ON bookings (booking_date);

-- 5. Payments table (Simulated Payments)
CREATE TABLE payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    payment_code VARCHAR(36) NOT NULL,
    booking_id INT NOT NULL,
    user_id INT NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    payment_method VARCHAR(30) NOT NULL,
    payment_status VARCHAR(20) NOT NULL DEFAULT 'Pending',
    is_simulated TINYINT(1) NOT NULL DEFAULT 1,
    transaction_ref VARCHAR(64) NULL,
    paid_at VARCHAR(32) NULL,
    created_at VARCHAR(32) NOT NULL,
    CONSTRAINT uq_payments_code UNIQUE (payment_code),
    CONSTRAINT uq_payments_booking UNIQUE (booking_id),
    CONSTRAINT fk_payments_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    CONSTRAINT fk_payments_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT chk_payments_method CHECK (payment_method IN ('UPI', 'Credit/Debit Card', 'Net Banking', 'Cash', 'Pay After Session')),
    CONSTRAINT chk_payments_status CHECK (payment_status IN ('Paid', 'Pending', 'Failed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_payments_user ON payments (user_id);
CREATE INDEX idx_payments_status ON payments (payment_status);

-- 6. Reviews table (1 review per completed booking)
CREATE TABLE reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    user_id INT NOT NULL,
    trainer_id INT NOT NULL,
    rating INT NOT NULL,
    comment TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Visible',
    moderation_note TEXT NULL,
    created_at VARCHAR(32) NOT NULL,
    CONSTRAINT uq_reviews_booking UNIQUE (booking_id),
    CONSTRAINT fk_reviews_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    CONSTRAINT fk_reviews_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_reviews_trainer FOREIGN KEY (trainer_id) REFERENCES trainers (id) ON DELETE CASCADE,
    CONSTRAINT chk_reviews_rating CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT chk_reviews_status CHECK (status IN ('Visible', 'Hidden'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_reviews_trainer ON reviews (trainer_id, status);

-- 7. Notifications table
CREATE TABLE notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    booking_id INT NULL,
    notif_type VARCHAR(40) NOT NULL,
    title VARCHAR(160) NOT NULL,
    message TEXT NOT NULL,
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    is_simulated TINYINT(1) NOT NULL DEFAULT 0,
    created_at VARCHAR(32) NOT NULL,
    CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_notifications_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_notifications_user_read ON notifications (user_id, is_read);

-- 8. Complaints table
CREATE TABLE complaints (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    booking_id INT NULL,
    subject VARCHAR(180) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Open',
    admin_response TEXT NULL,
    created_at VARCHAR(32) NOT NULL,
    updated_at VARCHAR(32) NOT NULL,
    CONSTRAINT fk_complaints_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_complaints_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE SET NULL,
    CONSTRAINT chk_complaints_status CHECK (status IN ('Open', 'In Progress', 'Resolved', 'Dismissed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_complaints_status ON complaints (status);
