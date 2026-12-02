SELECT movement.sequence, movement.recorded_at, movement.vendor, movement.item,
       movement.action, movement.quantity,
       stock.opening + SUM(
         CASE WHEN movement.action = 'restock' THEN movement.quantity ELSE -movement.quantity END
       ) OVER (
         PARTITION BY movement.vendor, movement.item
         ORDER BY movement.recorded_at, movement.sequence
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS on_hand
FROM movement
JOIN stock ON stock.vendor = movement.vendor AND stock.item = movement.item
ORDER BY movement.recorded_at, movement.sequence;
