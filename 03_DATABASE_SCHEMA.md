# Database Schema (Proposed Models)

The basic models to be used during development are summarized below. (To be modeled using an ORM. All tables and columns must be named in English).

1. **User Model:**
   * `id` (Primary Key)
   * `full_name` (String)
   * `email` (String, Unique)
   * `password_hash` (String - Bcrypt Hash)
   * `role` (String - 'admin' or 'user')
   * `encrypted_personal_data` (String - AES encrypted phone/ID info)

2. **Category Model:**
   * `id` (PK)
   * `name` (String - e.g., Theater, Cinema, Sports)

3. **SubCategory Model:**
   * `id` (PK)
   * `category_id` (Foreign Key)
   * `name` (String - e.g., Swimming, Fitness)

4. **Event/Session Model:**
   * `id` (PK)
   * `subcategory_id` (FK)
   * `title` (String - e.g., Hamlet, 18:00 Swimming Session)
   * `date_time` (Datetime)
   * `capacity` (Integer)
   * `current_bookings` (Integer)

5. **Reservation Model:**
   * `id` (PK)
   * `user_id` (FK)
   * `event_id` (FK)
   * `status` (String - 'Active', 'Cancelled', 'Completed')