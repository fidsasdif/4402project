SELECT s.ID,
       s.Name,
       s.Capacity,
       COUNT(p.ID) AS TotalPets,
       SUM(CASE WHEN p.AdoptionStatus != 'Adopted' THEN 1 ELSE 0 END) AS CurrentlyHoused
FROM Shelter s
LEFT JOIN Pet p ON p.Shelter_ID = s.ID
GROUP BY s.ID
ORDER BY s.ID;

SELECT s.ID AS Shelter_ID,
       s.Name AS Shelter_Name,
       COUNT(a.ID) AS Total_Applications,
       SUM(CASE WHEN a.Status = 'Pending' THEN 1 ELSE 0 END) AS Pending_Applications,
       SUM(CASE WHEN a.Status = 'Approved' THEN 1 ELSE 0 END) AS Approved_Applications,
       SUM(CASE WHEN a.Status = 'Denied' THEN 1 ELSE 0 END) AS Denied_Applications
FROM Shelter s
LEFT JOIN Application a ON s.ID = a.Shelter_ID
GROUP BY s.ID, s.Name
ORDER BY Pending_Applications DESC;

SELECT p.ID AS Pet_ID,
       p.Name AS Pet_Name,
       fs.Name AS From_Shelter,
       ts.Name AS To_Shelter,
       t.Date AS Transfer_Date,
       t.Reason AS Transfer_Reason
FROM Transfer t
INNER JOIN Pet p ON t.Pet_ID = p.ID
INNER JOIN Shelter fs ON t.From_Shelter_ID = fs.ID
INNER JOIN Shelter ts ON t.To_Shelter_ID = ts.ID
ORDER BY t.Date DESC;

SELECT s.ID AS Shelter_ID,
       s.Name AS Shelter_Name,
       st.Role,
       COUNT(st.ID) AS Total_Staff
FROM Shelter s
LEFT JOIN Staff st ON s.ID = st.Shelter_ID
GROUP BY s.ID, s.Name, st.Role
ORDER BY s.ID, Total_Staff DESC;

SELECT s.ID AS Shelter_ID,
       s.Name AS Shelter_Name,
       (SELECT COUNT(*)
        FROM Transfer t
        WHERE t.From_Shelter_ID = s.ID) AS Outgoing_Transfers,
       (SELECT COUNT(*)
        FROM Transfer t
        WHERE t.To_Shelter_ID = s.ID) AS Incoming_Transfers
FROM Shelter s
ORDER BY Incoming_Transfers DESC;
