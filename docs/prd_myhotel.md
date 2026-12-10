# Product Requirements Document (PRD): Sistem Reservasi Hotel

## 1. Ringkasan Eksekutif & Tujuan
Dokumen ini mendefinisikan kebutuhan fungsional dan arsitektur data untuk **Sistem Manajemen & Reservasi Hotel**. Tujuan utama sistem ini adalah mendigitalisasi proses pemesanan kamar secara *real-time*, mencegah terjadinya *double-booking* (overbooking), mempercepat proses *check-in* / *check-out* di resepsionis, serta mempermudah pengelolaan inventaris dan status kebersihan kamar.

---

## 2. Target Pengguna (User Personas)
1. **Tamu (Guest / Customer):** Pengguna yang mencari ketersediaan kamar, melakukan pemesanan mandiri (*online*), melakukan pembayaran, atau mengajukan pembatalan/reschedule.
2. **Resepsionis (Front Desk Staff):** Staf operasional yang memverifikasi kedatangan tamu (*check-in*), memproses kepulangan (*check-out*), serta mencatat pemesanan langsung (*walk-in*).
3. **Housekeeping Staff:** Petugas yang memperbarui status kebersihan kamar setelah tamu *check-out* agar kamar siap dijual kembali.
4. **Manajer Hotel (Admin):** Pengelola yang mengatur tipe kamar, tarif musiman (*dynamic pricing*), promo, dan melihat laporan okupansi serta pendapatan.

---

## 3. Ruang Lingkup Fitur Utama (Functional Requirements)

| ID | Fitur | Deskripsi Kebutuhan | Prioritas |
| :--- | :--- | :--- | :--- |
| **FR-01** | Pencarian Ketersediaan Kamar | Sistem dapat memfilter kamar yang tersedia berdasarkan rentang tanggal *check-in* dan *check-out*, jumlah tamu, serta tipe kamar tanpa bentrok dengan jadwal aktif lain. | Tinggi (P0) |
| **FR-02** | Pemesanan & Kunci Inventaris | Saat tamu membuat reservasi, sistem mengunci alokasi kamar sementara (*temporary hold* selama 30 menit) hingga pembayaran terkonfirmasi. | Tinggi (P0) |
| **FR-03** | Pembayaran & Otomatisasi Status | Integrasi *payment gateway* (VA, QRIS, Kartu Kredit) maupun pembayaran tunai di tempat yang otomatis mengubah status reservasi menjadi `CONFIRMED`. | Tinggi (P0) |
| **FR-04** | Manajemen Check-In & Check-Out | Resepsionis dapat menugaskan nomor kamar fisik spesifik saat *check-in* dan menghitung biaya tambahan (denda *late check-out* atau *minibar*) saat *check-out*. | Tinggi (P0) |
| **FR-05** | Pembatalan & Kebijakan Refund | Tamu dapat membatalkan pesanan sesuai batas waktu kebijakan hotel (misal: H-2 gratis, kurang dari H-2 dikenakan potongan). | Sedang (P1) |
| **FR-06** | Pembaruan Status Housekeeping | Kamar otomatis berstatus `DIRTY` setelah tamu *check-out* dan baru bisa dipesan/ditempati kembali setelah diubah menjadi `CLEAN` oleh tim *housekeeping*. | Sedang (P1) |

---

## 4. Diagram Status Reservasi (Reservation State Diagram)
Diagram berikut menggambarkan siklus hidup setiap transaksi reservasi sejak dibuat oleh tamu hingga selesai atau dibatalkan.

```mermaid
stateDiagram-v2
    [*] --> Pending_Payment : Tamu membuat reservasi

    Pending_Payment --> Confirmed : Pembayaran berhasil diverifikasi
    Pending_Payment --> Expired : Melewati batas waktu bayar (30 menit)
    Pending_Payment --> Cancelled : Dibatalkan oleh tamu sebelum bayar

    Confirmed --> Checked_In : Tamu tiba & registrasi di resepsionis
    Confirmed --> Cancelled : Tamu membatalkan (sesuai kebijakan refund)
    Confirmed --> No_Show : Tamu tidak hadir melewati batas waktu check-in

    Checked_In --> Checked_Out : Tamu menyelesaikan tagihan & mengembalikan kunci

    Checked_Out --> [*]
    Cancelled --> [*]
    Expired --> [*]
    No_Show --> [*]
```

### Penjelasan Transisi Status:
* **`Pending_Payment`**: Reservasi tercatat, kamar ditahan sementara menunggu pelunasan/DP.
* **`Confirmed`**: Pembayaran sah diterima; alokasi kamar dikunci untuk tanggal yang dipilih.
* **`Checked_In`**: Tamu resmi menempati nomor kamar fisik tertentu.
* **`Checked_Out`**: Masa inap berakhir, seluruh tagihan lunas, dan kamar diteruskan ke antrean *housekeeping*.
* **`Cancelled` / `Expired` / `No_Show`**: Status terminal di mana alokasi kamar otomatis dilepas kembali ke inventaris tersedia.

---

## 5. Diagram Relasi Data (Entity Relationship Diagram / ERD)
Struktur basis data dirancang menggunakan pendekatan relasional untuk menjaga integritas transaksi, riwayat pembayaran, dan ketersediaan unit kamar fisik.

```mermaid
erDiagram
    GUESTS ||--o{ RESERVATIONS : "membuat"
    ROOM_TYPES ||--o{ ROOMS : "mengkategorikan"
    ROOM_TYPES ||--o{ RESERVATION_ROOMS : "dipesan_pada"
    ROOMS ||--o{ RESERVATION_ROOMS : "dialokasikan_ke"
    RESERVATIONS ||--|{ RESERVATION_ROOMS : "mencakup"
    RESERVATIONS ||--o{ PAYMENTS : "memiliki"

    GUESTS {
        uuid guest_id PK
        string full_name
        string email
        string phone_number
        string identity_number "KTP / Paspor"
        timestamp created_at
    }

    ROOM_TYPES {
        uuid room_type_id PK
        string name "Standard, Deluxe, Suite"
        text description
        int max_occupancy
        decimal base_price_per_night
    }

    ROOMS {
        uuid room_id PK
        uuid room_type_id FK
        string room_number "Contoh: 101, 205"
        int floor
        enum housekeeping_status "CLEAN, DIRTY, MAINTENANCE"
    }

    RESERVATIONS {
        uuid reservation_id PK
        uuid guest_id FK
        string booking_code "Kode unik reservasi"
        date check_in_date
        date check_out_date
        int total_guests
        decimal total_amount
        enum status "PENDING_PAYMENT, CONFIRMED, CHECKED_IN, CHECKED_OUT, CANCELLED, EXPIRED, NO_SHOW"
        timestamp created_at
    }

    RESERVATION_ROOMS {
        uuid res_room_id PK
        uuid reservation_id FK
        uuid room_type_id FK
        uuid assigned_room_id FK "Diisi spesifik saat check-in"
        decimal agreed_price_per_night
    }

    PAYMENTS {
        uuid payment_id PK
        uuid reservation_id FK
        decimal amount
        enum payment_method "BANK_TRANSFER, QRIS, CREDIT_CARD, CASH"
        enum payment_status "PENDING, PAID, FAILED, REFUNDED"
        string transaction_ref
        timestamp paid_at
    }
```

### Catatan Desain Skema Data:
* **Pemisahan `ROOM_TYPES` dan `ROOMS`:** Saat tamu memesan secara *online*, sistem mengunci kuota berdasarkan `room_type_id` agar resepsionis tetap fleksibel mengatur penempatan nomor kamar fisik (`assigned_room_id`) saat hari kedatangan.
* **Tabel `RESERVATION_ROOMS`:** Memungkinkan satu kode booking (`RESERVATIONS`) menampung pemesanan lebih dari satu kamar sekaligus dalam satu transaksi pembayaran.

---

## 6. Aturan Bisnis & Edge Cases (Non-Functional & Validation Rules)
1. **Pencegahan Double-Booking:** Validasi ketersediaan wajib menggunakan transaksi database (*database locking*) pada rentang tanggal `check_in_date <= target_out AND check_out_date >= target_in` untuk status `PENDING_PAYMENT`, `CONFIRMED`, dan `CHECKED_IN`.
2. **Idempotensi Pembayaran:** Webhook dari *payment gateway* wajib mengecek `transaction_ref` agar notifikasi ganda tidak memicu pencatatan pembayaran dua kali.
3. **Audit Log:** Setiap perubahan status reservasi atau status *housekeeping* kamar harus mencatat ID staf dan waktu perubahan untuk keperluan audit operasional.