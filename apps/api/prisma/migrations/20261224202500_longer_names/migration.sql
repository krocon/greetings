-- AlterTable: Beide Spalten werden nur breiter, vorhandene Karten bleiben unverändert.
ALTER TABLE "cards" ALTER COLUMN "recipient" SET DATA TYPE VARCHAR(80),
ALTER COLUMN "sender" SET DATA TYPE VARCHAR(80);
