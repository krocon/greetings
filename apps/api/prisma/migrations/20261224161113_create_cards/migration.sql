-- CreateTable
CREATE TABLE "cards" (
    "id" SERIAL NOT NULL,
    "slug" VARCHAR(22) NOT NULL,
    "recipient" VARCHAR(40) NOT NULL,
    "message" VARCHAR(400) NOT NULL,
    "sender" VARCHAR(40) NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "cards_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "cards_slug_key" ON "cards"("slug");
