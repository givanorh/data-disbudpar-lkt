-- Skema basis data situs kinerja Disbudpar Langkat (SQLite >= 3.38).
-- Invarian dijaga di skema: rentang tahun, JSON valid, status dan peran terbatas.

CREATE TABLE IF NOT EXISTS pengguna (
    id             INTEGER PRIMARY KEY,
    nama_pengguna  TEXT    NOT NULL UNIQUE CHECK (length(nama_pengguna) BETWEEN 3 AND 40),
    hash_sandi     TEXT    NOT NULL,
    peran          TEXT    NOT NULL CHECK (peran IN ('editor', 'admin')),
    aktif          INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1)),
    dibuat_pada    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS laporan_tahun (
    tahun             INTEGER PRIMARY KEY CHECK (tahun BETWEEN 2000 AND 2100),
    data_draf         TEXT    NOT NULL CHECK (json_valid(data_draf)),
    data_terbit       TEXT             CHECK (data_terbit IS NULL OR json_valid(data_terbit)),
    versi             INTEGER NOT NULL DEFAULT 1 CHECK (versi >= 1),
    versi_terbit      INTEGER          CHECK (versi_terbit IS NULL OR versi_terbit BETWEEN 1 AND versi),
    hash_draf         TEXT    NOT NULL CHECK (length(hash_draf) = 64),
    diperbarui_pada   TEXT    NOT NULL,
    diperbarui_oleh   TEXT    NOT NULL,
    diterbitkan_pada  TEXT,
    diterbitkan_oleh  TEXT,
    CHECK ((data_terbit IS NULL) = (versi_terbit IS NULL))
);

CREATE TABLE IF NOT EXISTS riwayat (
    id        INTEGER PRIMARY KEY,
    tahun     INTEGER NOT NULL REFERENCES laporan_tahun (tahun) ON DELETE CASCADE,
    versi     INTEGER NOT NULL CHECK (versi >= 1),
    aksi      TEXT    NOT NULL CHECK (aksi IN ('impor', 'ubah', 'terbit')),
    pengguna  TEXT    NOT NULL,
    waktu     TEXT    NOT NULL,
    sha256    TEXT    NOT NULL CHECK (length(sha256) = 64),
    data      TEXT    NOT NULL CHECK (json_valid(data))
);

CREATE INDEX IF NOT EXISTS riwayat_tahun_idx ON riwayat (tahun, id DESC);
