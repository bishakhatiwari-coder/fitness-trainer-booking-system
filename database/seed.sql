-- =============================================================================
-- Fitness Trainer Booking System (FTBS) - MySQL Seed Data
-- =============================================================================
-- Demo Accounts (Passwords are hashed at import using SHA2 and transparently
-- upgraded to Werkzeug pbkdf2:sha256 on first login):
--   Admin   : admin@ftbs.local          / Admin@123
--   Trainers: aarav.sharma@ftbs.local   / Trainer@123 (and 8 more trainers)
--   Users   : rahul.das@ftbs.local      / User@123    (and 4 more users)
-- =============================================================================

USE ftbs_db;

SET @now = DATE_FORMAT(NOW(), '%Y-%m-%d %H:%i:%s');

-- 1 Administrator + 9 Trainers + 5 Users = 15 User records
INSERT INTO users (id, name, email, phone, password_hash, role, is_active, profile_bio, fitness_goal, created_at, updated_at) VALUES
(1,  'System Admin',     'admin@ftbs.local',         '9000000001', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:Admin@123', 256)),   'admin',   1, 'FTBS Platform Administrator', 'Platform Operations', @now, @now),
(2,  'Aarav Sharma',     'aarav.sharma@ftbs.local',  '9811000002', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:Trainer@123', 256)), 'trainer', 1, 'Ashtanga & Hatha Yoga specialist.', 'Flexibility & Mindfulness', @now, @now),
(3,  'Meera Nair',       'meera.nair@ftbs.local',    '9811000003', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:Trainer@123', 256)), 'trainer', 1, 'Sustainable fat-loss and metabolic conditioning coach.', 'Fat Loss', @now, @now),
(4,  'Rohan Kapoor',     'rohan.kapoor@ftbs.local',  '9811000004', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:Trainer@123', 256)), 'trainer', 1, 'Hypertrophy & strength progression coach.', 'Muscle Gain', @now, @now),
(5,  'Priya Menon',      'priya.menon@ftbs.local',   '9811000005', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:Trainer@123', 256)), 'trainer', 1, 'HIIT, endurance & marathon conditioning coach.', 'Cardio Endurance', @now, @now),
(6,  'Vikram Joshi',     'vikram.joshi@ftbs.local',  '9811000006', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:Trainer@123', 256)), 'trainer', 1, 'Pilates, functional mobility & posture correction.', 'Mobility & Rehab', @now, @now),
(7,  'Ananya Iyer',      'ananya.iyer@ftbs.local',   '9811000007', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:Trainer@123', 256)), 'trainer', 1, 'Vinyasa flow & prenatal yoga instructor.', 'Core & Balance', @now, @now),
(8,  'Kabir Verma',      'kabir.verma@ftbs.local',   '9811000008', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:Trainer@123', 256)), 'trainer', 1, 'Evidence-based body recomposition trainer.', 'Body Recomposition', @now, @now),
(9,  'Sneha Patel',      'sneha.patel@ftbs.local',   '9811000009', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:Trainer@123', 256)), 'trainer', 1, 'Zumba, athletic agility & cardio conditioning.', 'Stamina Boost', @now, @now),
(10, 'Dev Malhotra',     'dev.malhotra@ftbs.local',  '9811000010', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:Trainer@123', 256)), 'trainer', 1, 'Powerlifting & barbell strength coach.', 'Strength', @now, @now),
(11, 'Rahul Das',        'rahul.das@ftbs.local',     '9822000011', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:User@123', 256)),    'user',    1, 'Software engineering student building consistency.', 'Lean Muscle & Core', @now, @now),
(12, 'Neha Gupta',       'neha.gupta@ftbs.local',    '9822000012', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:User@123', 256)),    'user',    1, 'Morning runner aiming for 10K readiness.', 'Endurance & Weight Loss', @now, @now),
(13, 'Arjun Reddy',      'arjun.reddy@ftbs.local',   '9822000013', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:User@123', 256)),    'user',    1, 'Desk worker fixing posture and flexibility.', 'Flexibility & Mobility', @now, @now),
(14, 'Pooja Singh',      'pooja.singh@ftbs.local',   '9822000014', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:User@123', 256)),    'user',    1, 'Beginner exploring guided yoga & cardio.', 'General Fitness', @now, @now),
(15, 'Siddharth Rao',    'siddharth.rao@ftbs.local', '9822000015', CONCAT('mysql_sha256$ftbs_seed$', SHA2('ftbs_seed:User@123', 256)),    'user',    1, 'Strength enthusiast tracking weekly workouts.', 'Muscle Building', @now, @now);

-- 9 Trainers (all 5 specializations, fees 300..1500, 8 Verified + 1 Pending)
INSERT INTO trainers (id, user_id, specialization, qualifications, certifications, experience_years, session_fee, training_mode, bio, photo_url, location, verification_status, rating_avg, review_count, created_at, updated_at) VALUES
(1, 2,  'Yoga',            'B.Sc. Yogic Science, 500-Hr RYT',          'Yoga Alliance RYT-500, Pranayama Mastery',      7,  600.00,  'Both',      'Blends traditional Ashtanga alignment with breathwork for stress relief and joint longevity.', 'https://images.unsplash.com/photo-1544367567-0f2fcb009e0b?auto=format&fit=crop&w=600&q=80', 'Bengaluru', 'Verified', 5.00, 2, @now, @now),
(2, 3,  'Weight Loss',     'B.P.Ed., Certified Nutrition Specialist',  'ACE CPT, Precision Nutrition Level 1',          6,  850.00,  'Online',    'Designs sustainable calorie-smart workouts and progressive HIIT circuits for lasting fat loss.', 'https://images.unsplash.com/photo-1518611012118-696072aa579a?auto=format&fit=crop&w=600&q=80', 'Mumbai',    'Verified', 5.00, 1, @now, @now),
(3, 4,  'Muscle Building', 'M.Sc. Sports Biomechanics',                'NSCA-CSCS, K11 Certified Personal Trainer',     9,  1400.00, 'In-person', 'Structured hypertrophy programming with biomechanics-backed form coaching and progressive overload.', 'https://images.unsplash.com/photo-1583454110551-21f2fa2afe61?auto=format&fit=crop&w=600&q=80', 'Delhi NCR', 'Verified', 5.00, 1, @now, @now),
(4, 5,  'Cardio',          'Diploma in Athletic Conditioning',         'ACSM CPT, Marathon Endurance Specialist',       5,  500.00,  'Both',      'Heart-rate zone training, sprint intervals, and stamina programs tailored to every fitness level.', 'https://images.unsplash.com/photo-1571019614242-c5c5dee9f50b?auto=format&fit=crop&w=600&q=80', 'Hyderabad', 'Verified', 0.00, 0, @now, @now),
(5, 6,  'Other',           'BPT (Bachelor of Physiotherapy)',          'STOTT Pilates Certified, FRC Mobility',         8,  1200.00, 'Both',      'Focuses on Pilates core stability, spinal health, and athletic mobility for pain-free movement.', 'https://images.unsplash.com/photo-1534438327276-14e5300c3a48?auto=format&fit=crop&w=600&q=80', 'Pune',      'Verified', 0.00, 0, @now, @now),
(6, 7,  'Yoga',            'M.A. Yoga & Wellness',                     'RYT-200, Prenatal & Restorative Yoga',          4,  400.00,  'Online',    'Mindful Vinyasa flows designed for beginners, busy professionals, and evening wind-down routines.', 'https://images.unsplash.com/photo-1599901860904-17e6ed7083a0?auto=format&fit=crop&w=600&q=80', 'Chennai',   'Verified', 0.00, 0, @now, @now),
(7, 8,  'Weight Loss',     'Certified Strength & Conditioning Coach',  'ISSA CPT, Kettlebell Level 2',                  3,  350.00,  'In-person', 'Budget-friendly metabolic conditioning and kettlebell circuits for college students and beginners.', 'https://images.unsplash.com/photo-1567013127542-490d757e51fc?auto=format&fit=crop&w=600&q=80', 'Kolkata',   'Verified', 0.00, 0, @now, @now),
(8, 9,  'Cardio',          'B.Sc. Exercise Science',                   'NASM CPT, Licensed Zumba & Dance Fitness',      6,  750.00,  'Both',      'High-energy cardio, functional plyometrics, and rhythm-based conditioning that keeps workouts fun.', 'https://images.unsplash.com/photo-1594381898411-846e7d193883?auto=format&fit=crop&w=600&q=80', 'Ahmedabad', 'Verified', 0.00, 0, @now, @now),
(9, 10, 'Muscle Building', 'Certified Barbell & Powerlifting Coach',   'IPF Level 1 Coach, First Aid & CPR',            4,  1500.00, 'In-person', 'Competitive squat, bench, and deadlift technique coaching with periodized strength blocks.', 'https://images.unsplash.com/photo-1526506118085-60ce8714f8c5?auto=format&fit=crop&w=600&q=80', 'Bengaluru', 'Pending',  0.00, 0, @now, @now);

-- Availability slots across the next 14 days for verified trainers (3 slots/day for days 1..14)
INSERT INTO availability_slots (trainer_id, slot_date, start_time, end_time, status, created_at)
SELECT t.id,
       DATE_FORMAT(DATE_ADD(CURDATE(), INTERVAL d.day_offset DAY), '%Y-%m-%d'),
       s.start_time,
       s.end_time,
       'Available',
       @now
FROM trainers t
CROSS JOIN (
    SELECT 1 AS day_offset UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL
    SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL
    SELECT 9 UNION ALL SELECT 10 UNION ALL SELECT 11 UNION ALL SELECT 12 UNION ALL
    SELECT 13 UNION ALL SELECT 14
) d
CROSS JOIN (
    SELECT '07:00' AS start_time, '08:00' AS end_time UNION ALL
    SELECT '10:00' AS start_time, '11:00' AS end_time UNION ALL
    SELECT '18:00' AS start_time, '19:00' AS end_time
) s
WHERE t.verification_status = 'Verified';

-- Past slots for completed demo bookings
INSERT INTO availability_slots (trainer_id, slot_date, start_time, end_time, status, created_at) VALUES
(1, DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 5 DAY), '%Y-%m-%d'), '07:00', '08:00', 'Booked', @now),
(1, DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 3 DAY), '%Y-%m-%d'), '18:00', '19:00', 'Booked', @now),
(2, DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 4 DAY), '%Y-%m-%d'), '10:00', '11:00', 'Booked', @now),
(3, DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 2 DAY), '%Y-%m-%d'), '07:00', '08:00', 'Booked', @now),
(4, DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 1 DAY), '%Y-%m-%d'), '18:00', '19:00', 'Booked', @now);

-- Mark two upcoming slots as Booked for sample active bookings
UPDATE availability_slots
SET status = 'Booked'
WHERE (trainer_id = 1 AND slot_date = DATE_FORMAT(DATE_ADD(CURDATE(), INTERVAL 1 DAY), '%Y-%m-%d') AND start_time = '07:00')
   OR (trainer_id = 3 AND slot_date = DATE_FORMAT(DATE_ADD(CURDATE(), INTERVAL 2 DAY), '%Y-%m-%d') AND start_time = '18:00');

-- Sample bookings (5 Completed + 2 Confirmed upcoming)
INSERT INTO bookings (id, booking_code, user_id, trainer_id, slot_id, booking_date, start_time, end_time, training_mode, status, session_fee, notes, created_at, updated_at)
VALUES
(1, 'FTBS-2026-00001', 11, 1, (SELECT id FROM availability_slots WHERE trainer_id=1 AND slot_date=DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 5 DAY),'%Y-%m-%d') AND start_time='07:00' LIMIT 1), DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 5 DAY),'%Y-%m-%d'), '07:00', '08:00', 'Online',    'Completed', 600.00,  'Morning flexibility session', @now, @now),
(2, 'FTBS-2026-00002', 13, 1, (SELECT id FROM availability_slots WHERE trainer_id=1 AND slot_date=DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 3 DAY),'%Y-%m-%d') AND start_time='18:00' LIMIT 1), DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 3 DAY),'%Y-%m-%d'), '18:00', '19:00', 'In-person', 'Completed', 600.00,  'Back mobility & posture',     @now, @now),
(3, 'FTBS-2026-00003', 12, 2, (SELECT id FROM availability_slots WHERE trainer_id=2 AND slot_date=DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 4 DAY),'%Y-%m-%d') AND start_time='10:00' LIMIT 1), DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 4 DAY),'%Y-%m-%d'), '10:00', '11:00', 'Online',    'Completed', 850.00,  'Fat loss starter plan',       @now, @now),
(4, 'FTBS-2026-00004', 15, 3, (SELECT id FROM availability_slots WHERE trainer_id=3 AND slot_date=DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 2 DAY),'%Y-%m-%d') AND start_time='07:00' LIMIT 1), DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 2 DAY),'%Y-%m-%d'), '07:00', '08:00', 'In-person', 'Completed', 1400.00, 'Compound lift form check',    @now, @now),
(5, 'FTBS-2026-00005', 14, 4, (SELECT id FROM availability_slots WHERE trainer_id=4 AND slot_date=DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 1 DAY),'%Y-%m-%d') AND start_time='18:00' LIMIT 1), DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 1 DAY),'%Y-%m-%d'), '18:00', '19:00', 'Online',    'Completed', 500.00,  'Beginner HIIT endurance',     @now, @now),
(6, 'FTBS-2026-00006', 11, 1, (SELECT id FROM availability_slots WHERE trainer_id=1 AND slot_date=DATE_FORMAT(DATE_ADD(CURDATE(), INTERVAL 1 DAY),'%Y-%m-%d') AND start_time='07:00' LIMIT 1), DATE_FORMAT(DATE_ADD(CURDATE(), INTERVAL 1 DAY),'%Y-%m-%d'), '07:00', '08:00', 'Online',    'Confirmed', 600.00,  'Follow-up Ashtanga flow',     @now, @now),
(7, 'FTBS-2026-00007', 12, 3, (SELECT id FROM availability_slots WHERE trainer_id=3 AND slot_date=DATE_FORMAT(DATE_ADD(CURDATE(), INTERVAL 2 DAY),'%Y-%m-%d') AND start_time='18:00' LIMIT 1), DATE_FORMAT(DATE_ADD(CURDATE(), INTERVAL 2 DAY),'%Y-%m-%d'), '18:00', '19:00', 'In-person', 'Confirmed', 1400.00, 'Upper body strength',         @now, @now);

-- Sample payments (Simulated)
INSERT INTO payments (payment_code, booking_id, user_id, amount, payment_method, payment_status, is_simulated, transaction_ref, paid_at, created_at) VALUES
('PAY-2026-00001', 1, 11, 600.00,  'UPI',               'Paid',    1, 'SIM-UPI-10001', @now, @now),
('PAY-2026-00002', 2, 13, 600.00,  'Credit/Debit Card', 'Paid',    1, 'SIM-CRD-10002', @now, @now),
('PAY-2026-00003', 3, 12, 850.00,  'Net Banking',       'Paid',    1, 'SIM-NBK-10003', @now, @now),
('PAY-2026-00004', 4, 15, 1400.00, 'UPI',               'Paid',    1, 'SIM-UPI-10004', @now, @now),
('PAY-2026-00005', 5, 14, 500.00,  'Pay After Session', 'Pending', 1, 'SIM-PAS-10005', NULL, @now),
('PAY-2026-00006', 6, 11, 600.00,  'UPI',               'Paid',    1, 'SIM-UPI-10006', @now, @now);

-- Sample reviews (for 4 completed bookings; booking #5 left unreviewed so user pooja.singh can test submitting a review!)
INSERT INTO reviews (booking_id, user_id, trainer_id, rating, comment, status, created_at) VALUES
(1, 11, 1, 5, 'Aarav explained every posture clearly and tailored breathing cues for beginners.', 'Visible', @now),
(2, 13, 1, 5, 'My lower back stiffness dropped dramatically after just one guided mobility flow.', 'Visible', @now),
(3, 12, 2, 5, 'Meera gave a realistic workout cadence plus actionable habit targets. Highly recommend!', 'Visible', @now),
(4, 15, 3, 5, 'Rohan corrected my deadlift bracing immediately. Worth every rupee.', 'Visible', @now);

-- Sample notifications
INSERT INTO notifications (user_id, booking_id, notif_type, title, message, is_read, is_simulated, created_at) VALUES
(11, 6, 'booking_confirmed', 'Booking Confirmed (FTBS-2026-00006)', 'Your Yoga session with Aarav Sharma is confirmed for tomorrow at 07:00.', 0, 0, @now),
(11, 1, 'payment_update',    'Simulated Payment Paid',            'Simulated UPI payment of Rs. 600.00 for FTBS-2026-00001 succeeded.', 1, 1, @now),
(12, 7, 'booking_confirmed', 'Booking Confirmed (FTBS-2026-00007)', 'Your Muscle Building session with Rohan Kapoor is confirmed at 18:00.', 0, 0, @now),
(14, 5, 'payment_update',    'Pay After Session Pending',         'Your booking FTBS-2026-00005 is marked Completed. Please settle Rs. 500.00.', 0, 1, @now);

-- Sample complaint
INSERT INTO complaints (user_id, booking_id, subject, description, status, admin_response, created_at, updated_at) VALUES
(14, 5, 'Audio echo during online cardio session', 'Experienced brief audio echo in the first 5 minutes of the online video call.', 'Open', NULL, @now, @now);
